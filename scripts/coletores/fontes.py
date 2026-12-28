#!/usr/bin/env python3
"""Coletores por fonte: baixam da fonte pública, validam esquema/faixa e
fazem merge idempotente no histórico canônico (data/historico/*.json).
Entradas: APIs/arquivos públicos de cada fonte. Saídas: histórico
atualizado + dict de detalhe/contagens para o log da rodada.

Cada função devolve {'detalhe', 'novos', 'atualizados', 'descartados'} e
levanta exceção em falha da fonte — quem chama (rapido.py/diario.py)
isola a falha, registra no status.json e segue.
Somente biblioteca padrão; nenhum segredo: todas as fontes são públicas.
"""
import csv
import io
import json
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, timedelta

from comum import (BRT, METEOROLOGIA, agora_brt, agora_iso, arredondar,
                   baixar, baixar_json, carregar_historico,
                   detectar_saltos_datum, dentro, gravar_historico,
                   gravar_json, merge_dicts, merge_linhas, numero,
                   parse_dt_brt)

GEOCODE = 3518404
LAT, LON = -22.8167, -45.1928


# ---------------------------------------------------------------- INMET
def _inicio_fim_inmet(aviso):
    """inicio/fim da API já vêm em horário local com hora (fim 23:59).
    data_inicio/data_fim são a meia-noite UTC do dia — usar data_fim
    encerra o aviso no começo do último dia (correção do catálogo)."""
    inicio = aviso.get('inicio')
    fim = aviso.get('fim')
    if not inicio and aviso.get('data_inicio'):
        inicio = aviso['data_inicio'][:10] + ' ' + (aviso.get('hora_inicio') or '00:00')
    if not fim and aviso.get('data_fim'):
        fim = aviso['data_fim'][:10] + ' ' + (aviso.get('hora_fim') or '23:59')
    return inicio, fim


def coletar_inmet_avisos():
    dados = baixar_json('https://apiprevmet3.inmet.gov.br/avisos/ativos',
                        cabecalhos={'Accept': 'application/json'})
    if not isinstance(dados, dict) or not ({'hoje', 'futuro'} & set(dados)):
        raise ValueError(f'INMET: esquema inesperado {list(dados)[:5]}')
    vistos, abrangem, descartados = set(), [], 0
    for grupo in ('hoje', 'futuro'):
        for a in dados.get(grupo) or []:
            if a.get('codigo') in vistos:
                continue
            vistos.add(a.get('codigo'))
            geocodes = a.get('geocodes') or ''
            if isinstance(geocodes, list):
                geocodes = ','.join(str(g) for g in geocodes)
            if str(GEOCODE) not in [g.strip() for g in geocodes.split(',')]:
                continue
            inicio, fim = _inicio_fim_inmet(a)
            if not a.get('codigo') or not inicio or not fim or fim < inicio:
                descartados += 1
                continue
            abrangem.append({
                'codigo': a['codigo'], 'descricao': a.get('descricao'),
                'severidade': a.get('severidade'), 'cor': a.get('aviso_cor'),
                'inicio': inicio, 'fim': fim,
                'riscos': a.get('riscos'), 'instrucoes': a.get('instrucoes'),
                'emitido_em': a.get('created_at'), 'atualizado_em': a.get('updated_at'),
                'encerrado': 1 if a.get('encerrado') else 0,
                'municipios_afetados': (len(a['municipios'].split('),'))
                                        if a.get('municipios') else None),
                'microrregioes': a.get('microrregioes'), 'estados': a.get('estados'),
                'primeira_coleta': agora_iso(), 'ultima_coleta': agora_iso()})
    hist = carregar_historico('inmet-avisos.json')
    # primeira_coleta de aviso já conhecido não muda (merge estável)
    conhecidos = {r['codigo']: r for r in hist['avisos']}
    for r in abrangem:
        if r['codigo'] in conhecidos:
            r['primeira_coleta'] = conhecidos[r['codigo']].get('primeira_coleta')
            # ultima_coleta só avança se algo mudou; senão o merge é no-op
            if {**conhecidos[r['codigo']], 'ultima_coleta': r['ultima_coleta']} == r:
                r['ultima_coleta'] = conhecidos[r['codigo']].get('ultima_coleta')
    hist['avisos'], novos, atualizados = merge_dicts(
        hist['avisos'], abrangem, lambda r: r['codigo'])
    hist['avisos'].sort(key=lambda r: (r['inicio'], r['codigo']))
    gravar_historico('inmet-avisos.json', hist)
    # Snapshot que o site consome: vigentes E futuros já conhecidos
    # (fim >= agora), montado do histórico mesclado — não só dos ativos
    # deste instante. Quem decide o que está vigente é o navegador,
    # filtrando inicio/fim (BRT) na hora de exibir; assim um aviso que
    # entra em vigência amanhã aparece amanhã mesmo sem coleta nova, e
    # um vencido some da tela mesmo com snapshot velho (auditoria 1/2).
    agora = agora_brt()
    # encerrado=1 é aviso substituído/encerrado pela fonte mesmo com
    # fim futuro: fora dos vigentes/futuros (auditoria v1.5, item 4 —
    # 2 Ondas de Calor encerradas seguiam "vigentes" na tela).
    vigentes_e_futuros = [
        {'codigo': r['codigo'], 'descricao': r['descricao'],
         'severidade': r['severidade'], 'cor': r['cor'],
         'inicio': r['inicio'], 'fim': r['fim'],
         'riscos': r['riscos'], 'instrucoes': r['instrucoes'],
         'encerrado': 0}
        for r in hist['avisos']
        if not r.get('encerrado')
        and parse_dt_brt(r['fim']) and parse_dt_brt(r['fim']) >= agora]
    # vigentes_na_geracao + conferido_em: quando um aviso futuro entra
    # em vigência (ou vence), o conteúdo muda mesmo com a lista igual,
    # e o arquivo regrava com carimbo novo — gerado_em não congela
    # (antes o gravar_json normalizava o carimbo e não regravava).
    vigentes_agora = sorted(
        r['codigo'] for r in vigentes_e_futuros
        if parse_dt_brt(r['inicio']) and parse_dt_brt(r['inicio']) <= agora)
    gravar_json(os.path.join(METEOROLOGIA, 'avisos-inmet.json'),
                {'gerado_em': agora_iso(), 'conferido_em': agora_iso(),
                 'geocode': GEOCODE,
                 'criterio': 'vigentes e futuros conhecidos (fim >= geração, '
                             'encerrado=0); o navegador filtra inicio/fim '
                             'em BRT ao exibir',
                 'vigentes_na_geracao': vigentes_agora,
                 'avisos': vigentes_e_futuros})
    return {'detalhe': f'{len(vistos)} avisos ativos no Brasil, {len(abrangem)} '
                       f'abrangem Guaratinguetá',
            'novos': novos, 'atualizados': atualizados, 'descartados': descartados}


def coletar_previsao_inmet():
    dados = baixar_json(f'https://apiprevmet3.inmet.gov.br/previsao/{GEOCODE}')
    cidade = dados.get(str(GEOCODE)) if isinstance(dados, dict) else None
    if not cidade:
        raise ValueError('INMET previsão: sem a chave do município')
    hoje = agora_brt().date().isoformat()
    linhas, descartados = [], 0
    for data_br, periodos in cidade.items():
        try:
            dd, mm, aa = data_br.split('/')
            data = f'{aa}-{mm}-{dd}'
            date.fromisoformat(data)
        except Exception:
            descartados += 1
            continue
        for periodo, v in (periodos or {}).items():
            if not isinstance(v, dict):
                continue
            tmax, tmin = numero(v.get('temp_max')), numero(v.get('temp_min'))
            if not (dentro(tmax, -10, 50) and dentro(tmin, -10, 50)):
                descartados += 1
                continue
            linhas.append({'data_coleta': hoje, 'data_prevista': data, 'periodo': periodo,
                           'resumo': v.get('resumo'), 'temp_max': tmax, 'temp_min': tmin,
                           'dir_vento': v.get('dir_vento'), 'int_vento': v.get('int_vento')})
    hist = carregar_historico('previsoes.json')
    hist['inmet'], novos, atualizados = merge_dicts(
        hist['inmet'], linhas,
        lambda r: (r['data_coleta'], r['data_prevista'], r['periodo']))
    gravar_historico('previsoes.json', hist)
    return {'detalhe': f'previsão INMET {len(linhas)} períodos',
            'novos': novos, 'atualizados': atualizados, 'descartados': descartados}


# ---------------------------------------------------------------- CEMADEN
def coletar_cemaden():
    alertas_br = baixar_json('https://painelalertas.cemaden.gov.br/wsAlertas2')
    if not isinstance(alertas_br, dict) or 'alertas' not in alertas_br:
        raise ValueError('CEMADEN alertas: esquema inesperado')
    novos_alertas = []
    for a in alertas_br.get('alertas') or []:
        if a.get('codibge') != GEOCODE:
            continue
        novos_alertas.append({
            'cod_alerta': a.get('cod_alerta'), 'evento': a.get('evento'),
            'nivel': a.get('nivel'), 'status': a.get('status'),
            'criado_em': a.get('datahoracriacao'), 'atualizado_em': a.get('ult_atualizacao'),
            'latitude': a.get('latitude'), 'longitude': a.get('longitude'),
            'primeira_coleta': agora_iso(), 'ultima_coleta': agora_iso()})
    estacoes = baixar_json(
        'https://resources.cemaden.gov.br/graficos/interativo/getJson2.php?uf=SP')
    if not isinstance(estacoes, list) or not estacoes:
        raise ValueError('CEMADEN pluviômetros: lista vazia/inesperada')
    linhas, descartados = [], 0
    for e in estacoes:
        if e.get('codibge') != GEOCODE:
            continue
        try:
            d, h = e['datahoraUltimovalor'].split(' ')
            dd, mm, yy = d.split('/')
            data_hora = f'20{yy}-{mm}-{dd} {h} UTC'
        except Exception:
            descartados += 1
            continue
        valores = [numero(e.get(k)) for k in
                   ('ultimovalor', 'acc1hr', 'acc3hr', 'acc6hr', 'acc12hr',
                    'acc24hr', 'acc48hr', 'acc72hr', 'acc96hr')]
        if not all(dentro(v, 0, 1000) for v in valores):
            descartados += 1
            continue
        linhas.append([e['idestacao'], e['nomeestacao'], data_hora] +
                      [arredondar(v) for v in valores] + [agora_iso()])
    if not linhas:
        raise ValueError('CEMADEN: nenhum pluviômetro de Guaratinguetá na resposta')
    hist = carregar_historico('cemaden.json')
    conhecidos = {r['cod_alerta']: r for r in hist['alertas']}
    for r in novos_alertas:
        if r['cod_alerta'] in conhecidos:
            r['primeira_coleta'] = conhecidos[r['cod_alerta']].get('primeira_coleta')
            if {**conhecidos[r['cod_alerta']], 'ultima_coleta': r['ultima_coleta']} == r:
                r['ultima_coleta'] = conhecidos[r['cod_alerta']].get('ultima_coleta')
    hist['alertas'], na, aa = merge_dicts(hist['alertas'], novos_alertas,
                                          lambda r: r['cod_alerta'])
    # acumulados: chave estação+instante; coletado_em não força atualização
    existentes = {(l[0], l[2]): l for l in hist['acumulados']['dados']}
    novas_linhas = [l for l in linhas if (l[0], l[2]) not in existentes]
    todas = sorted(existentes.values(), key=lambda l: (l[2], l[0])) + novas_linhas
    todas.sort(key=lambda l: (l[2], l[0]))
    # retenção de 120 dias dos acumulados correntes (o diário é o canônico)
    corte = (agora_brt() - timedelta(days=120)).strftime('%Y-%m-%d')
    todas = [l for l in todas if l[2][:10] >= corte]
    hist['acumulados']['dados'] = todas
    gravar_historico('cemaden.json', hist)
    return {'detalhe': f'{len(alertas_br.get("alertas") or [])} alertas no Brasil, '
                       f'{len(novos_alertas)} em Guaratinguetá; '
                       f'{len(linhas)} pluviômetros',
            'novos': na + len(novas_linhas), 'atualizados': aa,
            'descartados': descartados}


def _diario_cemaden_de_acumulados(acumulados, hoje):
    """Dias fechados deriváveis dos acumulados correntes guardados.

    Método (auditoria 15): o acc1h da fonte vem nulo e o coletor rápido
    roda a cada 4–7 h, então somar acc1h nunca fecha o dia. O que a
    fonte sempre entrega é acc24h/48h/72h/96h no instante da amostra:
    acc24h(t) é a chuva das 24 h até t, e as diferenças acc48−acc24,
    acc72−acc48, acc96−acc72 são os três blocos de 24 h anteriores.
    Cada amostra gera, portanto, 4 janelas de 24 h; para cada dia local
    (BRT) escolhe-se a janela mais próxima da fronteira do dia
    (00h BRT), aceita se o deslocamento for <= 6 h — com coleta a cada
    4–7 h quase sempre há amostra a <= 3,5 h da fronteira. O total é
    estimativa da janela deslocada, rotulada origem='acc24h_janela';
    'leituras' guarda as horas da janela dentro do dia (24 − desloc.).
    Se um dia o acc1h voltar a vir preenchido, a soma horária com
    cobertura >= 20 h (origem='acc1h') tem qualidade maior e substitui.

    acumulados: linhas [id, nome, 'AAAA-MM-DD HH:MM UTC', ultimo,
    acc1h, acc3h, acc6h, acc12h, acc24h, acc48h, acc72h, acc96h, coleta].
    Devolve {(nome, dia_iso): [dia, mm, leituras, origem]} só de dias
    fechados (< hoje BRT)."""
    from datetime import datetime, time, timedelta as td
    candidatos = {}   # (nome, dia) -> (qualidade, linha)
    por_estacao_hora = {}
    for l in acumulados:
        instante = parse_dt_brt(l[2])  # '... UTC' -> BRT
        if instante is None:
            continue
        nome = l[1]
        if l[4] is not None:
            por_estacao_hora[(nome, instante.strftime('%Y-%m-%d %H'))] = \
                (instante, l[4])
        # janelas de 24 h terminando em t, t-24h, t-48h, t-72h
        acc = [l[8], l[9], l[10], l[11]]  # 24/48/72/96 h
        blocos = []
        if acc[0] is not None:
            blocos.append((instante, acc[0]))
        for i in (1, 2, 3):
            if acc[i] is not None and acc[i - 1] is not None:
                blocos.append((instante - td(hours=24 * i),
                               acc[i] - acc[i - 1]))
        for fim_janela, total in blocos:
            if total is None or total < -0.1 or total > 1000:
                continue  # diferença negativa além de arredondamento
            total = max(0.0, total)
            # dia local cuja fronteira final (00h BRT do dia seguinte)
            # está mais perto do fim da janela
            dia = (fim_janela - td(hours=12)).date()
            fronteira = datetime.combine(dia + td(days=1), time.min,
                                         tzinfo=BRT)
            desloc_h = abs((fim_janela - fronteira).total_seconds()) / 3600
            if desloc_h > 6 or dia.isoformat() >= hoje:
                continue
            leituras = round(24 - desloc_h)
            linha = [dia.isoformat(), arredondar(total), leituras,
                     'acc24h_janela']
            chave = (nome, dia.isoformat())
            qualidade = 100 + leituras
            if chave not in candidatos or qualidade > candidatos[chave][0]:
                candidatos[chave] = (qualidade, linha)
    # acc1h horário, quando existir, vence a janela deslocada
    dias_acc1h = defaultdict(list)
    for (nome, _hora), (instante, acc1h) in por_estacao_hora.items():
        dias_acc1h[(nome, instante.strftime('%Y-%m-%d'))].append(acc1h)
    for (nome, dia), valores in dias_acc1h.items():
        if dia >= hoje or len(valores) < 20:
            continue
        candidatos[(nome, dia)] = (
            500 + len(valores),
            [dia, arredondar(sum(valores)), len(valores), 'acc1h'])
    return {chave: linha for chave, (_q, linha) in candidatos.items()}


def _qualidade_diario_cemaden(linha):
    """csv (retroativo oficial) > acc1h somado > janela acc24h deslocada."""
    origem = linha[3] if len(linha) > 3 else ''
    if origem == 'csv':
        return 1000
    if origem == 'acc1h':
        return 500 + (linha[2] or 0)
    return 100 + (linha[2] or 0)


def derivar_cemaden_diario():
    """Fecha o diário CEMADEN a partir dos acumulados correntes.

    Ver _diario_cemaden_de_acumulados: janela de 24 h mais próxima da
    fronteira do dia local (deslocamento <= 6 h), viável com a cadência
    real de 4–7 h do coletor rápido. Dia sem janela aceitável não é
    gravado (fica buraco declarado, nunca zero)."""
    hist = carregar_historico('cemaden.json')
    hoje = agora_brt().date().isoformat()
    derivados = _diario_cemaden_de_acumulados(
        hist['acumulados']['dados'], hoje)
    novos = atualizados = 0
    for (nome, _dia), linha in sorted(derivados.items()):
        if nome not in hist['estacoes']:
            continue
        est = hist['estacoes'][nome]
        est['dados_diario'], n, a = merge_linhas(
            est['dados_diario'], [linha], lambda l: l[0],
            qualidade=_qualidade_diario_cemaden)
        novos += n
        atualizados += a
    gravar_historico('cemaden.json', hist)
    return {'detalhe': f'diário CEMADEN derivado de acc24h/48h/72h/96h '
                       f'(janela <=6h da fronteira do dia); '
                       f'{len(derivados)} dias-estação deriváveis',
            'novos': novos, 'atualizados': atualizados, 'descartados': 0}


# ---------------------------------------------------------------- Open-Meteo
def coletar_openmeteo():
    params = urllib.parse.urlencode({
        'latitude': LAT, 'longitude': LON, 'timezone': 'America/Sao_Paulo',
        'current': 'temperature_2m,relative_humidity_2m,apparent_temperature,'
                   'precipitation,weather_code,wind_speed_10m,wind_gusts_10m',
        'hourly': 'temperature_2m,precipitation,precipitation_probability,weather_code',
        'daily': 'weather_code,temperature_2m_max,temperature_2m_min,'
                 'precipitation_sum,precipitation_probability_max,uv_index_max,'
                 'sunrise,sunset',
        'forecast_days': '7', 'past_days': '2'})
    dados = baixar_json(f'https://api.open-meteo.com/v1/forecast?{params}')
    for chave in ('current', 'hourly', 'daily'):
        if chave not in dados:
            raise ValueError(f'Open-Meteo sem a chave {chave}')
    gravar_json(os.path.join(METEOROLOGIA, 'guaratingueta-hoje.json'),
                {'gerado_em': agora_iso(),
                 'fonte': 'Open-Meteo Forecast (CC BY 4.0)', 'previsao': dados})
    gravar_json(os.path.join(METEOROLOGIA, 'historico-recente.json'),
                {'gerado_em': agora_iso(),
                 'dias': [{'data': d, 'chuva_mm': p, 'temp_max': tmax, 'temp_min': tmin}
                          for d, p, tmax, tmin in zip(
                              dados['daily']['time'],
                              dados['daily']['precipitation_sum'],
                              dados['daily']['temperature_2m_max'],
                              dados['daily']['temperature_2m_min'])]})
    gravar_json(os.path.join(METEOROLOGIA, 'status-atualizacao.json'),
                {'ultima_atualizacao': agora_iso(), 'janelas_brt': ['horária']})
    # previsão guardada (conferência previsão × medido)
    hoje = agora_brt().date().isoformat()
    linhas = [{'data_coleta': hoje, 'data_prevista': d, 'temp_max': tmax,
               'temp_min': tmin, 'chuva_prevista_mm': p, 'prob_chuva_max': prob}
              for d, tmax, tmin, p, prob in zip(
                  dados['daily']['time'], dados['daily']['temperature_2m_max'],
                  dados['daily']['temperature_2m_min'],
                  dados['daily']['precipitation_sum'],
                  dados['daily']['precipitation_probability_max'])
              if dentro(tmax, -10, 50) and dentro(p, 0, 500)]
    hist = carregar_historico('previsoes.json')
    hist.setdefault('openmeteo', [])
    hist['openmeteo'], novos, atualizados = merge_dicts(
        hist['openmeteo'], linhas, lambda r: (r['data_coleta'], r['data_prevista']))
    gravar_historico('previsoes.json', hist)
    return {'detalhe': 'previsão 7 dias + snapshot meteorologia',
            'novos': novos, 'atualizados': atualizados, 'descartados': 0}


# ---------------------------------------------------------------- ANA
def _ana_diario(codigo, dias_janela=14):
    """Lê a telemetria ANA e agrega por dia fechado (local)."""
    fim = agora_brt().date() - timedelta(days=1)
    ini = fim - timedelta(days=dias_janela - 1)
    q = urllib.parse.urlencode({'codEstacao': codigo,
                                'dataInicio': ini.strftime('%d/%m/%Y'),
                                'dataFim': fim.strftime('%d/%m/%Y')})
    texto = baixar('https://telemetriaws1.ana.gov.br/ServiceANA.asmx/'
                   'DadosHidrometeorologicos?' + q, timeout=90).decode('utf-8', 'ignore')
    leituras = {}
    for bloco in re.findall(r'<DadosHidrometereologicos[^>]*>(.*?)</DadosHidrometereologicos>',
                            texto, re.S):
        dh = re.search(r'<DataHora>([^<]+)</DataHora>', bloco)
        if not dh:
            continue
        valores = {}
        for campo in ('Nivel', 'Vazao', 'Chuva'):
            m = re.search(rf'<{campo}>([^<]*)</{campo}>', bloco)
            v = numero(m.group(1)) if m else None
            if v is not None:
                valores[campo] = v
        if valores:
            leituras[dh.group(1).strip()] = valores
    if not leituras:
        raise ValueError(f'ANA {codigo}: nenhuma leitura na janela {ini}..{fim}')
    dias = defaultdict(lambda: {'n': [], 'v': [], 'c': []})
    for dh, v in leituras.items():
        if 'Nivel' in v and dentro(v['Nivel'], -100, 3000):
            dias[dh[:10]]['n'].append(v['Nivel'])
        if 'Vazao' in v and dentro(v['Vazao'], 0, 10000):
            dias[dh[:10]]['v'].append(v['Vazao'])
        if 'Chuva' in v and dentro(v['Chuva'], 0, 200):
            dias[dh[:10]]['c'].append(v['Chuva'])
    return dias


def coletar_ana():
    # 58204000: chuva oficial + rio Paraíba na mesma estação
    dias = _ana_diario('58204000')
    chuva_linhas, rio_linhas = [], []
    for dia in sorted(dias):
        d = dias[dia]
        chuva_linhas.append([dia,
                             arredondar(sum(d['c']), 1) if d['c'] else None,
                             len(d['c'])])
        if d['n'] or d['v']:
            rio_linhas.append([dia,
                               arredondar(sum(d['n']) / len(d['n'])) if d['n'] else None,
                               arredondar(max(d['n'])) if d['n'] else None,
                               arredondar(min(d['n'])) if d['n'] else None,
                               arredondar(sum(d['v']) / len(d['v'])) if d['v'] else None,
                               arredondar(max(d['v'])) if d['v'] else None,
                               max(len(d['n']), len(d['v']))])
    hist_chuva = carregar_historico('chuva-ana.json')
    hist_chuva['dados'], n1, a1 = merge_linhas(
        hist_chuva['dados'], chuva_linhas, lambda l: l[0],
        qualidade=lambda l: l[2] or 0)
    gravar_historico('chuva-ana.json', hist_chuva)

    hist_rios = carregar_historico('rios-ana.json')
    serie = hist_rios['series']['paraiba']
    serie['dados'], n2, a2 = merge_linhas(
        serie['dados'], rio_linhas, lambda l: l[0], qualidade=lambda l: l[6] or 0)
    # 58212150 Piagui
    dias_p = _ana_diario('58212150')
    piagui_linhas = []
    for dia in sorted(dias_p):
        d = dias_p[dia]
        piagui_linhas.append([dia,
                              arredondar(sum(d['n']) / len(d['n'])) if d['n'] else None,
                              arredondar(max(d['n'])) if d['n'] else None,
                              arredondar(min(d['n'])) if d['n'] else None,
                              arredondar(sum(d['v']) / len(d['v'])) if d['v'] else None,
                              arredondar(max(d['v'])) if d['v'] else None,
                              arredondar(sum(d['c']), 1) if d['c'] else None,
                              max(len(d['n']), len(d['v']), len(d['c']))])
    serie_p = hist_rios['series']['piagui']
    serie_p['dados'], n3, a3 = merge_linhas(
        serie_p['dados'], piagui_linhas, lambda l: l[0], qualidade=lambda l: l[7] or 0)
    gravar_historico('rios-ana.json', hist_rios)
    # salto de datum (troca de régua/sensor) não reprova a coleta, mas
    # fica nomeado no log/status; o snapshot marca a qualidade suspeita
    detalhe = (f'ANA janela 14d: chuva {len(chuva_linhas)} dias, '
               f'Paraíba {len(rio_linhas)}, Piagui {len(piagui_linhas)}')
    for rotulo, dados, idx_vazao in (('Paraíba', serie['dados'], 4),
                                     ('Piagui', serie_p['dados'], 4)):
        saltos = detectar_saltos_datum(
            [(l[0], l[1], l[idx_vazao]) for l in dados[-30:]])
        for s in saltos:
            detalhe += (f'; SALTO DE DATUM SUSPEITO {rotulo}: '
                        f"{s['de_cm']} cm em {s['de_data']} → {s['para_cm']} cm "
                        f"em {s['para_data']} sem vazão correspondente")
    return {'detalhe': detalhe,
            'novos': n1 + n2 + n3, 'atualizados': a1 + a2 + a3, 'descartados': 0}


# ---------------------------------------------------------------- SIBH
def coletar_sibh():
    fim = agora_brt().date()
    ini = fim - timedelta(days=14)
    hist = carregar_historico('sibh.json')
    novos = atualizados = descartados = 0
    for pref, serie in hist['series'].items():
        sid = serie['station_prefix_id']
        url = (f'https://cth.daee.sp.gov.br/sibh/api/v2/measurements'
               f'?station_prefix_ids[]={sid}&start_date={ini}&end_date={fim}'
               f'&group_type=day')
        dados = baixar_json(url, timeout=120)
        medicoes = dados.get('measurements') if isinstance(dados, dict) else None
        if medicoes is None:
            raise ValueError(f'SIBH {pref}: esquema inesperado')
        linhas = []
        for m in medicoes:
            dia = (m.get('date_hour') or m.get('min_date') or '')[:10]
            valor, vmax, vmin = numero(m.get('value')), numero(m.get('max_value')), \
                numero(m.get('min_value'))
            # faixa larga de sanidade; a unidade dos Mottas muda em 2025-08
            # (cm de nível -> cm de cota) e o bruto é guardado como vem
            if not dia or not dentro(valor, -1000, 200000):
                descartados += 1
                continue
            linhas.append([dia, arredondar(valor), arredondar(vmax),
                           arredondar(vmin), int(m.get('qtd') or 0)])
        serie['dados'], n, a = merge_linhas(
            serie['dados'], linhas, lambda l: l[0], qualidade=lambda l: l[4] or 0)
        novos += n
        atualizados += a
    gravar_historico('sibh.json', hist)
    return {'detalhe': 'SIBH Mottas/Rio Comprido/pluviômetro, janela 15d',
            'novos': novos, 'atualizados': atualizados, 'descartados': descartados}


# ---------------------------------------------------------------- ONS
def coletar_ons():
    ano = agora_brt().year
    url = ('https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/'
           f'dados_hidrologicos_di/DADOS_HIDROLOGICOS_RES_{ano}.csv')
    texto = io.TextIOWrapper(io.BytesIO(baixar(url, timeout=180)),
                             encoding='utf-8', errors='ignore', newline='')
    hist = carregar_historico('reservatorios-ons.json')
    por_nome = defaultdict(list)
    descartados = 0
    for r in csv.DictReader(texto, delimiter=';'):
        nome = (r.get('nom_reservatorio') or '').strip()
        if nome not in hist['series']:
            continue
        linha = [r['din_instante'][:10], arredondar(numero(r.get('val_nivelmontante'))),
                 arredondar(numero(r.get('val_volumeutilcon'))),
                 arredondar(numero(r.get('val_vazaoafluente'))),
                 arredondar(numero(r.get('val_vazaodefluente'))),
                 arredondar(numero(r.get('val_vazaoturbinada'))),
                 arredondar(numero(r.get('val_vazaovertida'))),
                 arredondar(numero(r.get('val_vazaonatural')))]
        # zero suspeito: volume e nível zerados juntos = falha da fonte,
        # não reservatório vazio (catálogo). Volume negativo/>100 é real.
        if linha[1] in (None, 0) and linha[2] in (None, 0):
            descartados += 1
            continue
        if not dentro(linha[2], -50, 200):
            descartados += 1
            continue
        por_nome[nome].append(linha)
    if not por_nome:
        raise ValueError(f'ONS: nenhum dos 4 reservatórios no CSV de {ano}')
    novos = atualizados = 0
    for nome, linhas in por_nome.items():
        serie = hist['series'][nome]
        serie['dados'], n, a = merge_linhas(serie['dados'], linhas, lambda l: l[0])
        novos += n
        atualizados += a
    gravar_historico('reservatorios-ons.json', hist)
    return {'detalhe': f'ONS diário {ano}: ' +
                       ', '.join(f'{k} {len(v)}d' for k, v in sorted(por_nome.items())),
            'novos': novos, 'atualizados': atualizados, 'descartados': descartados}


# ---------------------------------------------------------------- CPTEC
def coletar_cptec():
    raiz = ET.fromstring(baixar(
        'https://servicos.cptec.inpe.br/XML/cidade/2238/previsao.xml'))
    hoje = agora_brt().date().isoformat()
    linhas, descartados = [], 0
    for p in raiz.findall('previsao'):
        minima, maxima = numero(p.findtext('minima')), numero(p.findtext('maxima'))
        if not (p.findtext('dia') and dentro(minima, -10, 50)
                and dentro(maxima, -10, 50)):
            descartados += 1
            continue
        linhas.append({'data_coleta': hoje, 'data_previsao': p.findtext('dia'),
                       'condicao': p.findtext('tempo'), 'minima': minima,
                       'maxima': maxima, 'indice_uv': numero(p.findtext('iuv'))})
    if not linhas:
        raise ValueError('CPTEC: nenhuma previsão válida no XML')
    hist = carregar_historico('previsoes.json')
    hist['cptec'], novos, atualizados = merge_dicts(
        hist['cptec'], linhas, lambda r: (r['data_coleta'], r['data_previsao']))
    gravar_historico('previsoes.json', hist)
    return {'detalhe': f'CPTEC {len(linhas)} dias de previsão',
            'novos': novos, 'atualizados': atualizados, 'descartados': descartados}


# ---------------------------------------------------------------- CETESB
def coletar_cetesb():
    html = baixar('https://sistemasinter.cetesb.sp.gov.br/ar/php/'
                  'boletim_por_estacao.php').decode('utf-8', 'ignore')
    texto = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '|', html))
    m = re.search(r'Guaratinguetá\|+(\d+|--)\|+(\d{2}/\d{2}/\d{2})\|+'
                  r'(\d{2}:\d{2})\|+([A-Za-z0-9.]+)', texto)
    if not m:
        raise ValueError('CETESB: estação Guaratinguetá não encontrada no boletim')
    indice, d, hora, poluente = m.groups()
    if indice == '--':
        return {'detalhe': 'CETESB sem leitura no boletim ("--") — nada gravado',
                'novos': 0, 'atualizados': 0, 'descartados': 0}
    if not dentro(int(indice), 0, 500):
        raise ValueError(f'CETESB: índice fora da faixa: {indice}')
    dd, mm, yy = d.split('/')
    linha = [f'20{yy}-{mm}-{dd} {hora}', int(indice), poluente, agora_iso()]
    hist = carregar_historico('cetesb-ar.json')
    existentes = {l[0] for l in hist['dados']}
    if linha[0] in existentes:
        return {'detalhe': f'CETESB boletim {linha[0]} já guardado',
                'novos': 0, 'atualizados': 0, 'descartados': 0}
    hist['dados'] = sorted(hist['dados'] + [linha])
    gravar_historico('cetesb-ar.json', hist)
    return {'detalhe': f'CETESB IQAr {indice} ({poluente}) em {linha[0]}',
            'novos': 1, 'atualizados': 0, 'descartados': 0}


# ---------------------------------------------------------------- INPE
def coletar_inpe():
    total_novos = total_atualizados = examinados = 0
    sentinelas_risco_fogo = 0
    erros = []
    hist = carregar_historico('inpe-focos.json')
    for delta in (1, 0):
        dia = (agora_brt().date() - timedelta(days=delta)).strftime('%Y%m%d')
        url = ('https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/'
               f'diario/Brasil/focos_diario_br_{dia}.csv')
        try:
            conteudo = baixar(url, timeout=120).decode('utf-8', 'ignore')
        except Exception as e:
            erros.append(f'{dia}: {e}')
            continue
        focos = []
        for r in csv.DictReader(io.StringIO(conteudo)):
            examinados += 1
            if r.get('municipio_id') != str(GEOCODE):
                continue
            lat, lon = numero(r.get('lat')), numero(r.get('lon'))
            if not (dentro(lat, -23.5, -22.0) and dentro(lon, -46.0, -44.5)):
                continue
            # Sentinela do BDQueimadas: risco_fogo<0 (ex.: -999) é
            # "sem valor", não risco negativo — vira None (null),
            # nunca publicado como número (v1.8; inpe.py já filtrava).
            risco_fogo = numero(r.get('risco_fogo'))
            if risco_fogo is not None and risco_fogo < 0:
                risco_fogo = None
                sentinelas_risco_fogo += 1
            focos.append({'id': r['id'], 'data_hora_gmt': r['data_hora_gmt'],
                          'latitude': lat, 'longitude': lon,
                          'satelite': r.get('satelite'),
                          'dias_sem_chuva': numero(r.get('numero_dias_sem_chuva')),
                          'precipitacao': numero(r.get('precipitacao')),
                          'risco_fogo': risco_fogo,
                          'bioma': r.get('bioma'), 'frp': numero(r.get('frp'))})
        hist['focos'], n, a = merge_dicts(hist['focos'], focos, lambda r: r['id'])
        total_novos += n
        total_atualizados += a
    if len(erros) == 2:
        raise RuntimeError('INPE: ' + '; '.join(erros))
    for foco in hist['focos']:
        if isinstance(foco.get('risco_fogo'), (int, float)) \
                and foco['risco_fogo'] < 0:
            foco['risco_fogo'] = None
            sentinelas_risco_fogo += 1
    hist['focos'].sort(key=lambda r: r['data_hora_gmt'])
    gravar_historico('inpe-focos.json', hist)
    detalhe = f'INPE focos hoje+ontem ({examinados} linhas Brasil)'
    if erros:
        detalhe += f'; um arquivo falhou: {erros[0]}'
    if sentinelas_risco_fogo:
        detalhe += (f'; {sentinelas_risco_fogo} risco_fogo sentinela '
                    '(<0) convertido(s) para null')
    return {'detalhe': detalhe, 'novos': total_novos,
            'atualizados': total_atualizados,
            'descartados': 0}  # sentinela vira null; registro não é descartado


# ---------------------------------------------------------------- ERA5 / ONI
def coletar_era5():
    fim = agora_brt().date() - timedelta(days=1)
    ini = fim - timedelta(days=14)
    url = ('https://archive-api.open-meteo.com/v1/archive'
           f'?latitude={LAT}&longitude={LON}&start_date={ini}&end_date={fim}'
           '&daily=temperature_2m_max,temperature_2m_min,temperature_2m_mean,'
           'relative_humidity_2m_mean,wind_speed_10m_max,shortwave_radiation_sum,'
           'precipitation_sum&timezone=America%2FSao_Paulo')
    diario = baixar_json(url, timeout=90).get('daily') or {}
    if not diario.get('time'):
        raise ValueError('ERA5: resposta sem série diária')
    linhas, descartados = [], 0
    for i, dia in enumerate(diario['time']):
        linha = [dia, diario['temperature_2m_max'][i], diario['temperature_2m_min'][i],
                 diario['temperature_2m_mean'][i],
                 diario['relative_humidity_2m_mean'][i],
                 diario['wind_speed_10m_max'][i],
                 arredondar(diario['shortwave_radiation_sum'][i]),
                 diario['precipitation_sum'][i]]
        if not (dentro(linha[1], -10, 50) and dentro(linha[4], 0, 100)
                and dentro(linha[7], 0, 500)):
            descartados += 1
            continue
        linhas.append(linha)
    hist = carregar_historico('era5.json')
    hist['dados'], novos, atualizados = merge_linhas(
        hist['dados'], linhas, lambda l: l[0])
    gravar_historico('era5.json', hist)
    return {'detalhe': f'ERA5 janela {ini}..{fim} (fonte defasa alguns dias)',
            'novos': novos, 'atualizados': atualizados, 'descartados': descartados}


def coletar_oni():
    texto = baixar('https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt').decode()
    ordem = {t: i for i, t in enumerate(
        ['DJF', 'JFM', 'FMA', 'MAM', 'AMJ', 'MJJ', 'JJA', 'JAS', 'ASO', 'SON',
         'OND', 'NDJ'])}
    linhas, descartados = [], 0
    for linha_txt in texto.splitlines()[1:]:
        p = linha_txt.split()
        if len(p) != 4 or p[0] not in ordem:
            continue
        oni = numero(p[3])
        if oni is None or not dentro(oni, -5, 5):
            descartados += 1
            continue
        fase = 'El Niño' if oni >= 0.5 else 'La Niña' if oni <= -0.5 else 'Neutro'
        linhas.append([p[0], int(p[1]), oni, fase])
    if len(linhas) < 500:
        raise ValueError(f'ONI: só {len(linhas)} linhas — esquema mudou?')
    hist = carregar_historico('oni.json')
    hist['dados'], novos, atualizados = merge_linhas(
        hist['dados'], linhas, lambda l: (l[1], ordem[l[0]]))
    gravar_historico('oni.json', hist)
    return {'detalhe': f'ONI {len(linhas)} temporadas, última {linhas[-1]}',
            'novos': novos, 'atualizados': atualizados, 'descartados': descartados}


# ---------------------------------------------------------------- SAEG
_MESES_SAEG = {'janeiro': 1, 'fevereiro': 2, 'março': 3, 'marco': 3, 'abril': 4,
               'maio': 5, 'junho': 6, 'julho': 7, 'agosto': 8, 'setembro': 9,
               'outubro': 10, 'novembro': 11, 'dezembro': 12,
               'jan': 1, 'fev': 2, 'mar': 3, 'abr': 4, 'mai': 5, 'jun': 6,
               'jul': 7, 'ago': 8, 'set': 9, 'out': 10, 'nov': 11, 'dez': 12}


def _mes_ano_do_link(url):
    nome = url.rsplit('/', 1)[-1].lower()
    m = re.search(r'(janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|'
                  r'setembro|outubro|novembro|dezembro)[-_ ]?(20\d{2})', nome)
    if m:
        return int(m.group(2)), _MESES_SAEG[m.group(1).replace('ç', 'c')]
    m = re.search(r'\b(jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)(20\d{2})', nome)
    if m:
        return int(m.group(2)), _MESES_SAEG[m.group(1)]
    return None


def _texto_pdf(conteudo):
    """Texto de PDF simples (streams FlateDecode, strings TJ/Tj), só stdlib."""
    import zlib
    partes = []
    for stream in re.findall(rb'stream\r?\n(.*?)endstream', conteudo, re.S):
        try:
            decodificado = zlib.decompress(stream)
        except Exception:
            continue
        # só o stream da página (operadores BT/TJ); fontes embutidas também
        # contêm bytes "TJ" por acaso e sujam o fim do texto
        if b' TJ' not in decodificado or b'\nBT' not in decodificado:
            continue
        for m in re.findall(rb'\((?:\\.|[^\\()])*\)', decodificado):
            t = m[1:-1].decode('latin-1').replace('\\(', '(').replace('\\)', ')')
            if t.strip() and t != 'pt-BR' and all(ord(ch) >= 32 for ch in t):
                partes.append(t)
    return ''.join(partes)


def _parse_saeg(texto, sistemas_conhecidos):
    """Linhas CR-* concatenadas sem separador no PDF. Casa o sistema pelo
    nome conhecido mais longo e valida os 8 campos por faixa; qualquer
    linha que não feche reprova o mês inteiro (nada inventado)."""
    faixas = [(0, 5), (0, 5), None, None, (0, 200), (0, 5), (0, 3), (0, 14)]
    registros = []
    posicoes = [m.start() for m in re.finditer(r'CR-', texto)]
    if not posicoes:
        raise ValueError('SAEG: nenhum sistema CR-* no PDF')
    for i, pos in enumerate(posicoes):
        trecho = texto[pos:posicoes[i + 1] if i + 1 < len(posicoes) else len(texto)]
        sistema = next((s for s in sorted(sistemas_conhecidos, key=len, reverse=True)
                        if trecho.startswith(s)), None)
        if not sistema:
            raise ValueError(f'SAEG: sistema desconhecido em {trecho[:40]!r}')
        resto = trecho[len(sistema):]
        achou = _parse_saeg_campos(resto, faixas)
        if achou is None:
            raise ValueError(f'SAEG: linha não fecha para {sistema}: {resto[:60]!r}')
        registros.append({'sistema': sistema, 'aluminio': achou[0], 'cloro': achou[1],
                          'coli_fecal': achou[2], 'coli_total': achou[3],
                          'cor': achou[4], 'ferro': achou[5], 'fluoreto': achou[6],
                          'ph': achou[7]})
    return registros


def _parse_saeg_campos(resto, faixas):
    """Busca das fronteiras entre os 8 campos colados. Pontua o formato
    (",dd" vale mais que ",d", que vale mais que inteiro) e só aceita a
    melhor solução se ela for única — ambiguidade reprova o mês."""
    resto = resto.strip()
    solucoes = []

    # peso por campo: fluoreto/ferro/cloro vêm quase sempre com 2 casas,
    # cor com 1 ou nenhuma — é o que desempata fronteiras coladas
    pesos = [2, 2, 0, 0, 1, 2, 3, 2]

    def pontos(texto_num, campo):
        if ',' in texto_num:
            return pesos[campo] * (2 if len(texto_num.split(',')[1]) == 2 else 1)
        return 0

    def rec(pos, campo, acumulado, score):
        if len(solucoes) > 200:
            return
        if campo == 8:
            # a última linha do PDF pode vir seguida de lixo de outro stream
            if not resto[pos:pos + 1].isdigit():
                solucoes.append((score, acumulado))
            return
        if faixas[campo] is None:
            for palavra in ('Ausência', 'Presença'):
                if resto.startswith(palavra, pos):
                    rec(pos + len(palavra), campo + 1, acumulado + [palavra], score + 2)
            m = re.match(r'\d+(?:,\d+)?', resto[pos:])
            if m:
                rec(pos + m.end(), campo + 1, acumulado + [m.group(0)], score)
            return
        m = re.match(r'\d+(?:,\d+)?', resto[pos:])
        if not m:
            return
        texto_num = m.group(0)
        for corte in range(1, len(texto_num) + 1):
            candidato = texto_num[:corte]
            if candidato.endswith(','):
                continue
            if ',' in candidato and len(candidato.split(',')[1]) > 2:
                continue  # valores da SAEG têm no máximo 2 casas
            if len(candidato.split(',')[0]) > 1 and candidato.startswith('0'):
                continue  # "01,3" não é formato da fonte; é fronteira errada
            valor = float(candidato.replace(',', '.'))
            if faixas[campo][0] <= valor <= faixas[campo][1]:
                rec(pos + corte, campo + 1, acumulado + [valor],
                    score + pontos(candidato, campo))

    rec(0, 0, [], 0)
    if not solucoes:
        return None
    melhor = max(s for s, _ in solucoes)
    vencedoras = {tuple(v) for s, v in solucoes if s == melhor}
    return list(vencedoras.pop()) if len(vencedoras) == 1 else None

# Mod_Security da SAEG devolve 406 para UA simples; GET com cabeçalhos de
# navegador funciona (verificado localmente em 23/12/2026)
_CABECALHOS_SAEG = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/131.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/pdf',
    'Accept-Language': 'pt-BR,pt;q=0.9'}


def coletar_saeg():
    html = baixar('https://saeg.net.br/qualidade-de-agua/',
                  cabecalhos=_CABECALHOS_SAEG).decode('utf-8', 'ignore')
    links = sorted(set(re.findall(
        r'href=["\']([^"\']+\.pdf)["\']', html, re.I)))
    if not links:
        raise ValueError('SAEG: nenhum PDF na página de qualidade')
    hist = carregar_historico('saeg-qualidade.json')
    meses_guardados = {(r['ano'], r['mes']) for r in hist['registros']}
    sistemas = {r['sistema'] for r in hist['registros']}
    novos = 0
    detalhes = []
    for link in links:
        mes_ano = _mes_ano_do_link(link)
        if not mes_ano or mes_ano in meses_guardados:
            continue
        ano, mes = mes_ano
        conteudo = baixar(link, timeout=90, cabecalhos=_CABECALHOS_SAEG)
        registros = _parse_saeg(_texto_pdf(conteudo), sistemas)
        if len(registros) < 20:
            raise ValueError(f'SAEG {ano}-{mes:02d}: só {len(registros)} sistemas')
        for r in registros:
            r.update({'ano': ano, 'mes': mes})
            # ordem de chaves estável igual à semeadura
            hist['registros'].append(
                {'ano': ano, 'mes': mes, 'sistema': r['sistema'],
                 'aluminio': r['aluminio'], 'cloro': r['cloro'],
                 'coli_fecal': r['coli_fecal'], 'coli_total': r['coli_total'],
                 'cor': r['cor'], 'ferro': r['ferro'], 'fluoreto': r['fluoreto'],
                 'ph': r['ph']})
        novos += len(registros)
        detalhes.append(f'{ano}-{mes:02d}: {len(registros)} sistemas')
    hist['registros'].sort(key=lambda r: (r['ano'], r['mes'], r['sistema']))
    gravar_historico('saeg-qualidade.json', hist)
    return {'detalhe': 'SAEG ' + ('; '.join(detalhes) if detalhes
                                  else 'sem mês novo na página'),
            'novos': novos, 'atualizados': 0, 'descartados': 0}
