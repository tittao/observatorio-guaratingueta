#!/usr/bin/env python3
"""Gera os snapshots JSON que o site consome (data/*.json) a partir do
histórico canônico versionado (data/historico/*.json).
Entradas: data/historico/*.json. Saídas: data/*.json das telas.
Rodado pelos coletores ao fim de cada coleta; sem rede, só transforma.

Uso: python3 scripts/gerar_snapshots.py [--historico data/historico] [--saida data]
Somente biblioteca padrão — roda no GitHub Actions após cada coleta.
Inclui data/financas.json (scripts/coletores/financas.py, a partir de
historico/siconfi.json + bcb.json + referencias.json/ibge_financas).
Cada bloco é isolado (v1.6): histórico ausente/ilegível ou recusa de
monotonicidade num snapshot loga e segue — os outros snapshots e o
commit do resto acontecem; exit 0 se algum snapshot foi gerado/conferido.
Antes lia o banco local alertas.db; agora a fonte é o histórico, para a
autonomia não depender da máquina de ninguém. A semeadura do histórico a
partir do banco é scripts/coletores/semear_historico.py (uso local).
Regras: campo vazio é sem leitura (null), nunca zero; chuva oficial
ANA/CEMADEN; ERA5/Open-Meteo é modelo e vai rotulado como tal.
QC pluviométrico (scripts/coletores/qc.py): dias/meses suspeitos
(consistência temporal/espacial + lista fixa auditada) saem marcados
qualidade='suspeito' em chuva.json/cemaden.json e excluídos de
sequência seca/chuvosa, climatologia mensal, recordes (extremos e
janelas) e distribuição diária, com antes/depois em qc.efeito; o
dado bruto (serie_diaria, totais mensais/anuais) é preservado.
planos.json e data/geografia/* são manuais/anuais e não são tocados aqui.
"""
import argparse
import calendar
import json
import math
import os
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'scripts', 'coletores'))
from comum import (VERSAO, RegressaoError, detectar_saltos_datum,  # noqa: E402
                   parse_dt_brt, quantil_tipo7, verificar_monotonicidade)
import financas as financas_mod  # noqa: E402
import qc as qc_mod  # noqa: E402

AGORA = datetime.now(timezone(timedelta(hours=-3))).isoformat(timespec='seconds')
RECUSAS = []  # snapshots recusados pela trava de monotonicidade
FALHAS = []   # blocos que falharam isolados (histórico ausente etc.)
GERADOS = []  # snapshots gravados ou conferidos sem mudança

# --- Regras metodológicas v1.8 (parecer 28/12/2026, frente A) ---
# Mês com menos de 25 dias com leitura não tem total mensal publicável:
# total_mm/pct_normal saem null (nunca zero, nunca soma parcial disfarçada
# de mês); a soma dos dias existentes vai em total_parcial_mm, rotulada.
MIN_DIAS_LEITURA_MES = 25
# ANA telemétrica: 96 leituras/dia (15 min). Dia com <96 é parcial
# (parcial=true). Limiar mínimo declarado: abaixo de 77 leituras (~80%
# do dia) a cobertura é insuficiente — o dia ganha
# abaixo_limiar_minimo=true e entra na contagem do mês/ano; o total do
# dia é mantido (é soma do que foi medido, subestima o dia), mas não
# pode ser lido como dia fechado.
LEITURAS_ESPERADAS_DIA_ANA = 96
LIMIAR_MIN_LEITURAS_DIA_ANA = 77
# Climatologia mensal com n<30 anos: quantis extremos (p10/p90/p95/p99)
# são suprimidos (null) — com n=7, p99 é extrapolação do máximo.
MIN_N_CLIMATOLOGIA_QUANTIS_EXTREMOS = 30


def normalizar_tipo_desastre(valor):
    """Grafia do Atlas: 'Inundaes'/'Inundação' (erradas na fonte
    capturada) viram 'Inundações' na geração — e referencias.json foi
    corrigido na v1.6, então a regeneração não reintroduz o erro."""
    if isinstance(valor, str) and valor.strip().lower() in (
            'inundaes', 'inundação', 'inundacao', 'inundações'):
        return 'Inundações'
    return valor


def meta(fonte, periodo, cobertura, ressalvas):
    return {'fonte': fonte, 'periodo': periodo, 'cobertura': cobertura,
            'ressalvas': ressalvas, 'gerado_em': AGORA,
            'versao_ferramenta': VERSAO}


def gravar(saida, nome, obj):
    caminho = os.path.join(saida, nome)
    try:
        # Trava de monotonicidade: snapshot gerado de histórico velho
        # (rollback) não sobrescreve snapshot mais novo já gravado.
        verificar_monotonicidade(caminho, obj)
    except RegressaoError:
        RECUSAS.append(nome)
        print(nome, 'RECUSADO pela trava de monotonicidade (mantido o '
                    'arquivo existente); bloco isolado, rodada segue')
        return False
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    texto = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    if os.path.exists(caminho):
        with open(caminho, encoding='utf-8') as f:
            anterior = f.read()
        # gerado_em sozinho não é mudança de dado: sem isso o workflow
        # commitaria de hora em hora mesmo com a fonte parada
        import re
        normalizar = lambda t: re.sub(  # noqa: E731
            r'"(gerado_em|conferido_em)":"[^"]+"', r'"\1":""', t)
        if normalizar(anterior) == normalizar(texto):
            print(nome, 'sem mudança')
            GERADOS.append(nome)
            return True
    with open(caminho + '.tmp', 'w', encoding='utf-8') as f:
        f.write(texto)
    os.replace(caminho + '.tmp', caminho)
    print(nome, len(texto.encode('utf-8')))
    GERADOS.append(nome)
    return True


def pct(valores, p):
    # Quantil tipo 7 padronizado (comum.quantil_tipo7) — estimador único.
    q = quantil_tipo7(valores, p)
    return None if q is None else round(q, 2)


def percentil_de(valor, valores):
    v = [x for x in valores if x is not None]
    if valor is None or not v:
        return None
    return round(100 * sum(1 for x in v if x <= valor) / len(v), 1)


def resumo(valores, climatologia=False):
    v = [x for x in valores if x is not None]
    if not v:
        return {'n': 0, 'metodo_quantil': 'tipo 7 (interpolação linear)'}
    suprimir = climatologia and len(v) < MIN_N_CLIMATOLOGIA_QUANTIS_EXTREMOS
    r = {'n': len(v), 'min': round(min(v), 2),
         'p10': None if suprimir else pct(v, 10), 'p25': pct(v, 25),
         'mediana': pct(v, 50), 'media': round(statistics.mean(v), 2),
         'p75': pct(v, 75),
         'p90': None if suprimir else pct(v, 90),
         'p95': None if suprimir else pct(v, 95),
         'p99': None if suprimir else pct(v, 99),
         'max': round(max(v), 2),
         'metodo_quantil': 'tipo 7 (interpolação linear)'}
    if suprimir:
        r['quantis_suprimidos'] = ['p10', 'p90', 'p95', 'p99']
        r['motivo_supressao'] = (f'n={len(v)} < {MIN_N_CLIMATOLOGIA_QUANTIS_EXTREMOS} '
                                 'anos: quantil extremo seria extrapolação; '
                                 'publicados só min/p25/mediana/média/p75/max')
    return r


def d(s):
    return date.fromisoformat(str(s)[:10])


def linhas_dict(colunas, dados):
    return [dict(zip(colunas, linha)) for linha in dados]


def limpar_foco(foco):
    """Sentinela da fonte não é medição: risco_fogo<0 (ex.: -999 do
    BDQueimadas) vira null, nunca valor publicado (v1.8)."""
    f = dict(foco)
    rf = f.get('risco_fogo')
    if isinstance(rf, (int, float)) and rf < 0:
        f['risco_fogo'] = None
    return f


def resumo_focos(focos):
    """Focos por satélite + episódios agrupados (estimativa simples).

    Somar detecções de vários satélites duplica o mesmo evento. O
    satélite de referência das estatísticas oficiais do INPE é o
    AQUA_M-T; quando ele não está na lista, isso é declarado e o total
    todos-satélites NÃO é apresentado como contagem de incêndios.
    Episódio agrupado: agrupamento guloso de detecções a até 1,5 km e
    até 3 h de outra do mesmo episódio — estimativa de leitura, não
    área queimada nem incêndio confirmado."""
    por_satelite = dict(Counter(f.get('satelite') or '?' for f in focos))
    episodios = []
    for f in sorted(focos, key=lambda x: str(x.get('data_hora_gmt') or '')):
        try:
            quando = datetime.fromisoformat(str(f['data_hora_gmt']))
            lat, lon = float(f['latitude']), float(f['longitude'])
        except (KeyError, TypeError, ValueError):
            continue
        for ep in episodios:
            if abs((quando - ep['_ultimo']).total_seconds()) > 3 * 3600:
                continue
            # ~111 km por grau de latitude; longitude corrigida pela lat.
            dlat = (lat - ep['_lat']) * 111.0
            dlon = (lon - ep['_lon']) * 111.0 * math.cos(math.radians(lat))
            if math.hypot(dlat, dlon) <= 1.5:
                ep['deteccoes'] += 1
                ep['satelites'] = sorted(set(ep['satelites'])
                                          | {f.get('satelite') or '?'})
                ep['_ultimo'] = max(ep['_ultimo'], quando)
                break
        else:
            episodios.append({'inicio_gmt': str(f.get('data_hora_gmt')),
                              'latitude': lat, 'longitude': lon,
                              'deteccoes': 1,
                              'satelites': [f.get('satelite') or '?'],
                              '_ultimo': quando, '_lat': lat, '_lon': lon})
    for ep in episodios:
        ep['fim_gmt'] = ep.pop('_ultimo').isoformat(sep=' ')
        ep.pop('_lat'), ep.pop('_lon')
    referencia = por_satelite.get('AQUA_M-T')
    return {
        'total_deteccoes_todos_satelites': len(focos),
        'por_satelite': por_satelite,
        'satelite_referencia': 'AQUA_M-T (referência oficial INPE)',
        'deteccoes_satelite_referencia': referencia,
        'nota_referencia': (None if referencia is not None else
                            'nenhuma detecção do satélite de referência '
                            'AQUA_M-T nesta lista: o total todos-satélites '
                            'soma sensores diferentes e duplica eventos; '
                            'usar por_satelite/episódios, não o total, '
                            'como contagem'),
        'episodios_agrupados_estimados': len(episodios),
        'metodo_agrupamento': ('guloso: detecções a até 1,5 km e até 3 h '
                               'de outra do episódio; estimativa de '
                               'leitura, não área queimada'),
        'episodios': episodios,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--historico', default=os.path.join(RAIZ, 'data', 'historico'))
    ap.add_argument('--saida', default=os.path.join(RAIZ, 'data'))
    a = ap.parse_args()

    def hist(nome):
        # Ausente/ilegível: log alto e bloco pulado, sem derrubar os
        # outros snapshots (publicação à prova de deleção, v1.6).
        try:
            with open(os.path.join(a.historico, nome),
                      encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f'[HISTÓRICO AUSENTE] {nome}: bloco pulado, snapshot '
                  f'existente mantido; restaurar do Git.', flush=True)
            raise
        except Exception as e:
            print(f'[HISTÓRICO ILEGÍVEL] {nome}: {type(e).__name__}: '
                  f'{e}; bloco pulado, snapshot existente mantido.',
                  flush=True)
            raise

    # ---------- QC PLUVIOMÉTRICO (pré-passe) ----------
    # Roda uma vez sobre ANA + CEMADEN (a divergência é entre
    # estações) e alimenta os blocos CHUVA ANA e CEMADEN. Histórico
    # ausente aqui não derruba nada: a estação some do QC (regras
    # espaciais sem referência se calam) e o bloco dono do histórico
    # falha isolado como antes, com o log próprio.
    def hist_qc(nome):
        try:
            with open(os.path.join(a.historico, nome),
                      encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None

    h_chuva_qc = hist_qc('chuva-ana.json')
    h_cem_qc = hist_qc('cemaden.json')
    series_qc = {}
    if h_chuva_qc:
        series_qc[qc_mod.ESTACAO_ANA] = h_chuva_qc['dados']
    if h_cem_qc:
        for nome_est, est_qc in h_cem_qc.get('estacoes', {}).items():
            series_qc[nome_est] = est_qc['dados_diario']
    qc_resultado = qc_mod.avaliar(series_qc) if series_qc else None
    if qc_resultado:
        print('[QC] dias/meses suspeitos por estação: ' + '; '.join(
            f"{nome}: {resumo_qc['dias_suspeitos']}d/"
            f"{resumo_qc['meses_suspeitos']}m"
            for nome, resumo_qc in qc_resultado['resumo'].items()),
            flush=True)

    def bloco_qc(estacao, efeito=None, periodos_todos=False):
        """Bloco qc publicado no snapshot da estação: método, regras,
        ocorrências dela, dias/meses suspeitos e resumo da rede.
        Enxuto de propósito (snapshot é baixado pela página): o
        motivo completo vai uma vez em ocorrencias e em
        meses[].motivos_qc; dia suspeito só aponta as regras."""
        if not qc_resultado:
            return None
        bloco = {
            'metodo': qc_resultado['metodo'],
            'regras': qc_resultado['regras'],
            'periodos_suspeitos_conhecidos': [
                p for p in qc_resultado['periodos_suspeitos_conhecidos']
                if periodos_todos or p['estacao'] == estacao],
            'ocorrencias': [o for o in qc_resultado['ocorrencias']
                            if o['estacao'] == estacao],
            'dias_suspeitos': [
                {'data': dia['data'], 'qualidade': dia['qualidade'],
                 'regras': dia['regras']}
                for dia in qc_resultado['dias_suspeitos'].get(
                    estacao, [])],
            'meses_suspeitos': [
                {chave: mes[chave] for chave in
                 ('ano', 'mes', 'qualidade', 'dias_suspeitos',
                  'dias_com_leitura', 'regras')}
                for mes in qc_resultado['meses_suspeitos'].get(
                    estacao, [])],
            'resumo_todas_estacoes': qc_resultado['resumo'],
        }
        if efeito is not None:
            bloco['efeito_antes_depois'] = efeito
        return bloco

    # ---------- CHUVA ANA ----------
    try:
        h_chuva = h_chuva_qc or hist('chuva-ana.json')
        qc_dias_ana = qc_mod.dias_suspeitos_set(qc_resultado,
                                                qc_mod.ESTACAO_ANA)
        qc_meses_ana = qc_mod.meses_suspeitos_set(qc_resultado,
                                                  qc_mod.ESTACAO_ANA)
        qc_mes_info_ana = {
            (m['ano'], m['mes']): m for m in
            (qc_resultado or {}).get('meses_suspeitos', {}).get(
                qc_mod.ESTACAO_ANA, [])}
        # Dia parcial: total somado de menos de 96 leituras (15 min) subestima
        # o dia; marcado parcial=true em vez de passar por dia fechado.
        # Abaixo do limiar mínimo declarado (77 leituras ≈ 80% do dia):
        # abaixo_limiar_minimo=true (cobertura insuficiente).
        # qualidade='suspeito' é marca do QC (qc.py), não correção:
        # mm bruto fica como medido; a exclusão é só das estatísticas
        # declaradas (sequências, climatologia, recordes).
        chuva = [{'data': l[0], 'mm': l[1], 'leituras': l[2],
                  'parcial': l[1] is not None
                  and (l[2] or 0) < LEITURAS_ESPERADAS_DIA_ANA,
                  'abaixo_limiar_minimo': l[1] is not None
                  and (l[2] or 0) < LIMIAR_MIN_LEITURAS_DIA_ANA,
                  'qualidade': ('suspeito' if l[0] in qc_dias_ana
                                else 'ok')}
                 for l in h_chuva['dados']]
        normais = h_chuva['normais']
        normal_mes = {r['mes']: r['precipitacao_mm'] for r in normais}
        por_ano, por_mes = defaultdict(list), defaultdict(list)
        for r in chuva:
            dt = d(r['data'])
            por_ano[dt.year].append(r)
            por_mes[(dt.year, dt.month)].append(r)
        anos = []
        for ano in sorted(por_ano):
            rs = por_ano[ano]
            validos = [r for r in rs if r['mm'] is not None]
            dias_no_ano = 366 if calendar.isleap(ano) else 365
            anos.append({'ano': ano, 'total_mm': round(sum(r['mm'] for r in validos), 1),
                         'dias_com_leitura': len(validos),
                         # Real: calendário menos dias com leitura (inclui
                         # buracos sem registro e, no ano em curso/inicial,
                         # dias fora da cobertura — ver dias_registrados).
                         'dias_sem_leitura': dias_no_ano - len(validos),
                         'dias_no_ano': dias_no_ano,
                         'dias_registrados': len(rs),
                         # 2018 começa em 06/12 e o ano corrente não
                         # fechou: dias_sem_leitura alto aí é cobertura
                         # parcial da série, não falha de leitura.
                         'cobertura_ano': ('parcial' if len(rs) < dias_no_ano
                                           else 'calendario_completo'),
                         'dias_parciais': sum(1 for r in rs if r['parcial']),
                         'dias_abaixo_limiar_minimo': sum(
                             1 for r in rs if r['abaixo_limiar_minimo']),
                         'dias_chuva': sum(1 for r in validos if r['mm'] >= 0.2),
                         'dias_10mm': sum(1 for r in validos if r['mm'] >= 10),
                         'dias_25mm': sum(1 for r in validos if r['mm'] >= 25),
                         'dias_50mm': sum(1 for r in validos if r['mm'] >= 50),
                         'maior_dia_mm': max((r['mm'] for r in validos), default=None),
                         # QC: total_mm/maior_dia_mm acima são o bruto
                         # medido; ano com mês suspeito sai marcado e
                         # ganha as variantes sem os meses/dias
                         # suspeitos (antes/depois calculável, sem
                         # apagar o bruto).
                         'qualidade': ('suspeito' if any(
                             a_qc == ano for a_qc, _ in qc_meses_ana)
                             else 'ok'),
                         'dias_suspeitos': sum(
                             1 for r in rs
                             if r['qualidade'] == 'suspeito'),
                         'meses_suspeitos': [
                             f'{a_qc:04d}-{m_qc:02d}'
                             for a_qc, m_qc in sorted(qc_meses_ana)
                             if a_qc == ano],
                         'total_excluindo_meses_suspeitos_mm': round(sum(
                             r['mm'] for r in validos
                             if (ano, d(r['data']).month)
                             not in qc_meses_ana), 1),
                         'maior_dia_sem_suspeitos_mm': max(
                             (r['mm'] for r in validos
                              if r['qualidade'] != 'suspeito'),
                             default=None),
                         'completo': len(validos) >= 360})
        meses = []
        for (ano, mes) in sorted(por_mes):
            rs = por_mes[(ano, mes)]
            validos = [r for r in rs if r['mm'] is not None]
            total_parcial = round(sum(r['mm'] for r in validos), 1)
            dias_no_mes = calendar.monthrange(ano, mes)[1]
            # Mês sem leitura ou com <25 dias com leitura: total mensal
            # NÃO é publicável (null, nunca zero nem soma parcial como
            # se fosse o mês). A soma do que existe fica rotulada em
            # total_parcial_mm para leitura de mês em curso/falho.
            mes_valido = len(validos) >= MIN_DIAS_LEITURA_MES
            meses.append({'ano': ano, 'mes': mes,
                          'total_mm': total_parcial if mes_valido else None,
                          'total_parcial_mm': total_parcial if validos else None,
                          'mes_valido': mes_valido,
                          'motivo_total_null': None if mes_valido else (
                              'sem leitura no mês' if not validos else
                              f'apenas {len(validos)} dias com leitura '
                              f'(< {MIN_DIAS_LEITURA_MES}): total mensal '
                              'não publicável; ver total_parcial_mm'),
                          'normal_mm': normal_mes[mes],
                          'pct_normal': (round(100 * total_parcial
                                               / normal_mes[mes], 1)
                                         if mes_valido and normal_mes[mes]
                                         else None),
                          'dias_com_leitura': len(validos),
                          'dias_no_mes': dias_no_mes,
                          'dias_sem_leitura': dias_no_mes - len(validos),
                          'dias_registrados': len(rs),
                          'dias_parciais': sum(1 for r in rs if r['parcial']),
                          'dias_abaixo_limiar_minimo': sum(
                              1 for r in rs if r['abaixo_limiar_minimo']),
                          'dias_chuva': sum(1 for r in validos if r['mm'] >= 0.2),
                          'maior_dia_mm': max((r['mm'] for r in validos), default=None),
                          # QC: total_mm segue o bruto medido, mas mês
                          # suspeito sai marcado e fora da
                          # climatologia mensal (ver clim_mes).
                          'qualidade': ('suspeito' if (ano, mes)
                                        in qc_meses_ana else 'ok'),
                          'dias_suspeitos': qc_mes_info_ana.get(
                              (ano, mes), {}).get('dias_suspeitos', 0),
                          'regras_qc': qc_mes_info_ana.get(
                              (ano, mes), {}).get('regras', []),
                          'motivos_qc': qc_mes_info_ana.get(
                              (ano, mes), {}).get('motivos', [])})

        def sequencias(pred, excluir_suspeitos=True):
            # Dia suspeito quebra a sequência (não conta como dia
            # seco nem chuvoso): a sequência de 81 dias de 2019 era
            # falha do pluviômetro, não seca. excluir_suspeitos=False
            # reproduz o cálculo antigo, para o antes/depois do QC.
            melhor = atual = 0
            ini = fim = ini_atual = None
            anterior = None
            for r in chuva:
                dt = d(r['data'])
                vale = (r['mm'] is not None and pred(r['mm'])
                        and not (excluir_suspeitos
                                 and r['qualidade'] == 'suspeito'))
                ok = (vale
                      and (anterior is None or (dt - anterior).days == 1))
                if ok:
                    if atual == 0:
                        ini_atual = dt
                    atual += 1
                    if atual > melhor:
                        melhor, ini, fim = atual, ini_atual, dt
                else:
                    atual = 1 if vale else 0
                    ini_atual = dt if atual else None
                    if atual > melhor:
                        melhor, ini, fim = atual, ini_atual, dt
                anterior = dt
            return {'dias': melhor, 'inicio': str(ini), 'fim': str(fim)}

        def janelas_recordes(excluir_suspeitos=True):
            # Janela com dia suspeito não é recorde: total de período
            # com sub-registro não compete com período íntegro.
            janelas = {}
            for tam in (3, 7, 15, 30, 60, 90):
                melhor = None
                for i in range(len(chuva) - tam + 1):
                    trecho = chuva[i:i + tam]
                    if any(r['mm'] is None for r in trecho):
                        continue
                    if excluir_suspeitos and any(
                            r['qualidade'] == 'suspeito' for r in trecho):
                        continue
                    if (d(trecho[-1]['data'])
                            - d(trecho[0]['data'])).days != tam - 1:
                        continue
                    soma = sum(r['mm'] for r in trecho)
                    if melhor is None or soma > melhor['total_mm']:
                        melhor = {'total_mm': round(soma, 1),
                                  'inicio': trecho[0]['data'],
                                  'fim': trecho[-1]['data']}
                janelas[f'{tam}d'] = melhor
            return janelas

        janelas = janelas_recordes()
        janelas_antes_qc = janelas_recordes(excluir_suspeitos=False)
        ult = chuva[-1]
        ult_dt = d(ult['data'])

        def acumulado(dias, ate=ult_dt):
            rs = [r for r in chuva if ate - timedelta(days=dias - 1) <= d(r['data']) <= ate]
            v = [r for r in rs if r['mm'] is not None]
            return {'total_mm': round(sum(r['mm'] for r in v), 1),
                    'dias_com_leitura': len(v), 'dias': dias}

        mes_atual = [m for m in meses if m['ano'] == ult_dt.year and m['mes'] == ult_dt.month][0]
        ano_atual = [x for x in anos if x['ano'] == ult_dt.year][0]

        def acum_ate(ano, mes, dia):
            rs = [r for r in chuva if d(r['data']).year == ano
                  and d(r['data']) <= date(ano, mes, dia) and r['mm'] is not None]
            return round(sum(r['mm'] for r in rs), 1), len(rs)

        comparativo_ano = [{'ano': ano,
                            'acumulado_mm': acum_ate(ano, ult_dt.month, ult_dt.day)[0],
                            'dias_com_leitura': acum_ate(ano, ult_dt.month, ult_dt.day)[1],
                            # Acumulado bruto; ano com mês suspeito até
                            # a data sai marcado (não comparável limpo).
                            'qualidade': ('suspeito' if any(
                                a_qc == ano and m_qc <= ult_dt.month
                                for a_qc, m_qc in qc_meses_ana)
                                else 'ok')}
                           for ano in sorted(por_ano)]
        # Recordes diários sem dia suspeito; o bruto segue em
        # serie_diaria/meses, e o maior dia de antes fica no efeito.
        extremos = sorted([r for r in chuva if r['mm'] is not None
                           and r['qualidade'] != 'suspeito'],
                          key=lambda r: -r['mm'])[:30]
        extremos_antes_qc = sorted(
            [r for r in chuva if r['mm'] is not None],
            key=lambda r: -r['mm'])[:30]
        clim_mes = []
        clim_efeito_qc = []
        for mes in range(1, 13):
            validos_mes = [m for m in meses
                           if m['mes'] == mes
                           and m['total_mm'] is not None
                           and m['dias_com_leitura']
                           >= MIN_DIAS_LEITURA_MES]
            # Mês suspeito fora da climatologia: total contaminado
            # (ex.: out/2019 = 0,0 mm) derrubava a mediana do mês.
            totais = [m['total_mm'] for m in validos_mes
                      if m['qualidade'] != 'suspeito']
            totais_antes = [m['total_mm'] for m in validos_mes]
            excluidos = [f"{m['ano']:04d}-{mes:02d}"
                         for m in validos_mes
                         if m['qualidade'] == 'suspeito']
            clim_mes.append({'mes': mes, 'normal_modelo_mm': normal_mes[mes],
                             'serie': resumo(totais, climatologia=True),
                             'meses_excluidos_qc': excluidos,
                             'n_antes_qc': len(totais_antes)})
            if excluidos:
                clim_efeito_qc.append({
                    'mes': mes, 'meses_excluidos_qc': excluidos,
                    'n_antes': len(totais_antes), 'n_depois': len(totais),
                    'mediana_antes_mm': resumo(
                        totais_antes, climatologia=True)['mediana'],
                    'mediana_depois_mm': resumo(
                        totais, climatologia=True)['mediana']})
        distribuicao = resumo([r['mm'] for r in chuva
                               if r['mm'] and r['mm'] >= 0.2
                               and r['qualidade'] != 'suspeito'])
        distribuicao_antes_qc = resumo(
            [r['mm'] for r in chuva if r['mm'] and r['mm'] >= 0.2])
        # Antes/depois calculável do QC: o que cada estatística
        # publicada era sem a exclusão e o que passou a ser.
        qc_efeito_ana = {
            'sequencia_seca_antes': sequencias(
                lambda mm: mm < 0.2, excluir_suspeitos=False),
            'sequencia_seca_depois': sequencias(lambda mm: mm < 0.2),
            'sequencia_chuvosa_antes': sequencias(
                lambda mm: mm >= 0.2, excluir_suspeitos=False),
            'sequencia_chuvosa_depois': sequencias(
                lambda mm: mm >= 0.2),
            'janelas_recordes_antes': janelas_antes_qc,
            'janelas_recordes_depois': janelas,
            'maior_dia_antes': (extremos_antes_qc[0]
                                if extremos_antes_qc else None),
            'maior_dia_depois': extremos[0] if extremos else None,
            'climatologia_mensal_afetada': clim_efeito_qc,
            'distribuicao_diaria_antes': {
                'n': distribuicao_antes_qc['n'],
                'mediana': distribuicao_antes_qc.get('mediana')},
            'distribuicao_diaria_depois': {
                'n': distribuicao['n'],
                'mediana': distribuicao.get('mediana')},
        }
        gravar(a.saida, 'chuva.json', {
            'meta': meta('ANA, estação telemétrica 58204000 (Paraíba do Sul em Guaratinguetá); '
                         'normais Climate-Data.org 1991–2021 (modelo)',
                         f"{chuva[0]['data']} a {ult['data']}",
                         f"{sum(1 for r in chuva if r['mm'] is not None)} dias com leitura "
                         f"de {len(chuva)}",
                         'Dia sem leitura é null, nunca zero. Dia com menos de 96 '
                         'leituras é parcial (parcial=true): o total subestima o dia; '
                         'abaixo do limiar mínimo declarado de 77 leituras/dia '
                         '(~80% do dia) o dia é abaixo_limiar_minimo=true, cobertura '
                         'insuficiente. Mês com menos de 25 dias com leitura tem '
                         'total_mm/pct_normal null (soma existente em '
                         'total_parcial_mm, rotulada). dias_no_mes é o calendário '
                         'e dias_sem_leitura = dias_no_mes - dias_com_leitura. '
                         'Climatologia mensal (n<30 anos) suprime p10/p90/p95/p99; '
                         'quantil tipo 7 em todo o repositório. 2021 e 2022 têm '
                         'falhas longas e não são comparáveis como ano completo. '
                         'Normal é referência modelada, não medição. '
                         'QC pluviométrico (bloco qc): dia/mês/ano com '
                         "qualidade='suspeito' (consistência temporal/espacial "
                         '+ lista fixa auditada, ex.: set–nov/2019) mantém o '
                         'valor bruto em serie_diaria/meses/anos, mas fica '
                         'fora de sequencia_seca/chuvosa, climatologia_mensal, '
                         'extremos_diarios, janelas_recordes e '
                         'distribuicao_diaria; antes/depois em '
                         'qc.efeito_antes_depois.'),
            'atual': {'data': ult['data'], 'ultimo_dia_mm': ult['mm'],
                      'ultimo_dia_parcial': ult['parcial'],
                      'ultimo_dia_abaixo_limiar_minimo':
                          ult['abaixo_limiar_minimo'],
                      'ultimo_dia_leituras': ult['leituras'],
                      'acumulados': {f'{n}d': acumulado(n) for n in (1, 3, 7, 15, 30, 60, 90)},
                      'mes': mes_atual, 'ano': ano_atual,
                      'pct_normal_anual': round(
                          100 * ano_atual['total_mm'] / sum(normal_mes.values()), 1)},
            'anos': anos, 'meses': meses, 'comparativo_ano_ate_data': comparativo_ano,
            'climatologia_mensal': clim_mes, 'normais': normais,
            'extremos_diarios': extremos, 'janelas_recordes': janelas,
            'sequencia_chuvosa': qc_efeito_ana['sequencia_chuvosa_depois'],
            'sequencia_seca': qc_efeito_ana['sequencia_seca_depois'],
            'distribuicao_diaria': distribuicao,
            'qc': bloco_qc(qc_mod.ESTACAO_ANA, efeito=qc_efeito_ana,
                           periodos_todos=True),
            'dias_parciais': [r['data'] for r in chuva if r['parcial']],
            'dias_abaixo_limiar_minimo': [r['data'] for r in chuva
                                          if r['abaixo_limiar_minimo']],
            'limiar_minimo_leituras_dia': LIMIAR_MIN_LEITURAS_DIA_ANA,
            'leituras_esperadas_dia': LEITURAS_ESPERADAS_DIA_ANA,
            'serie_diaria': [[r['data'], r['mm']] for r in chuva]})
    except Exception as e:  # bloco isolado: segue a rodada
        FALHAS.append('CHUVA ANA')
        print('[BLOCO FALHOU] CHUVA ANA: '
              f'{type(e).__name__}: {e}; snapshot existente '
              'mantido, outros blocos seguem.', flush=True)

    # ---------- CEMADEN ----------
    try:
        h_cem = h_cem_qc or hist('cemaden.json')
        cem_out, coords = {}, {}
        total_cem = 0
        for nome, est in h_cem['estacoes'].items():
            coords[nome] = [est['latitude'], est['longitude']]
            # origem preservada no snapshot (csv/acc1h/acc24h_janela):
            # dia derivado de janela não pode passar por medição somada
            serie = [[l[0], l[1], l[2], l[3] if len(l) > 3 else None]
                     for l in est['dados_diario']]
            total_cem += len(serie)
            # QC da estação: bruto preservado em serie_diaria/totais;
            # mês/ano suspeito marcado qualidade='suspeito', com
            # variantes sem meses/dias suspeitos (antes/depois).
            qc_dias_est = qc_mod.dias_suspeitos_set(qc_resultado, nome)
            qc_meses_est = qc_mod.meses_suspeitos_set(qc_resultado, nome)
            qc_mes_info_est = {
                (m['ano'], m['mes']): m for m in
                (qc_resultado or {}).get('meses_suspeitos', {}).get(
                    nome, [])}
            por_ano_cem = defaultdict(list)
            por_mes_cem = defaultdict(list)
            for l in est['dados_diario']:
                por_ano_cem[int(l[0][:4])].append(l)
                por_mes_cem[(int(l[0][:4]), int(l[0][5:7]))].append(l)
            meses_cem = []
            for (ano, mes), rs in sorted(por_mes_cem.items()):
                validos = [x for x in rs if x[1] is not None]
                meses_cem.append({
                    'ano': ano, 'mes': mes,
                    'total_mm': (round(sum(x[1] for x in validos), 1)
                                 if validos else None),
                    'dias_com_leitura': len(validos),
                    'dias_sem_leitura': len(rs) - len(validos),
                    'mes_valido': len(validos) >= MIN_DIAS_LEITURA_MES,
                    'maior_dia_mm': max((x[1] for x in validos),
                                        default=None),
                    'qualidade': ('suspeito' if (ano, mes) in qc_meses_est
                                  else 'ok'),
                    'dias_suspeitos': qc_mes_info_est.get(
                        (ano, mes), {}).get('dias_suspeitos', 0),
                    'regras_qc': qc_mes_info_est.get(
                        (ano, mes), {}).get('regras', []),
                    'motivos_qc': qc_mes_info_est.get(
                        (ano, mes), {}).get('motivos', [])})
            cem_out[nome] = {
                'cod': est['cod_estacao'], 'serie_diaria': serie,
                'qualidade': ('suspeito' if qc_meses_est else 'ok'),
                'meses': meses_cem,
                'qc': bloco_qc(nome),
                # null é sem leitura, nunca zero: soma/máximo só dos
                # dias com leitura, com a contagem de dias sem leitura
                'anos': [{'ano': ano,
                          'total_mm': round(sum(
                              x[1] for x in rs if x[1] is not None), 1),
                          'dias': len(rs),
                          'dias_com_leitura': sum(
                              1 for x in rs if x[1] is not None),
                          'dias_sem_leitura': sum(
                              1 for x in rs if x[1] is None),
                          'leituras': sum(x[2] or 0 for x in rs),
                          'maior_dia_mm': max(
                              (x[1] for x in rs if x[1] is not None),
                              default=None),
                          'qualidade': ('suspeito' if any(
                              a_qc == ano for a_qc, _ in qc_meses_est)
                              else 'ok'),
                          'dias_suspeitos': sum(
                              1 for x in rs if x[0] in qc_dias_est),
                          'meses_suspeitos': [
                              f'{a_qc:04d}-{m_qc:02d}'
                              for a_qc, m_qc in sorted(qc_meses_est)
                              if a_qc == ano],
                          'total_excluindo_meses_suspeitos_mm': round(
                              sum(x[1] for x in rs if x[1] is not None
                                  and (ano, int(x[0][5:7]))
                                  not in qc_meses_est), 1),
                          'maior_dia_sem_suspeitos_mm': max(
                              (x[1] for x in rs if x[1] is not None
                               and x[0] not in qc_dias_est),
                              default=None)}
                         for ano, rs in sorted(por_ano_cem.items())]}
        acumulados = h_cem['acumulados']['dados']
        ult_coleta = max((l[12] for l in acumulados), default=None)
        atuais = [{'id_estacao': l[0], 'nome_estacao': l[1],
                   'data_hora_ultimo_valor': l[2], 'ultimo_valor': l[3],
                   'acc_1h': l[4], 'acc_3h': l[5], 'acc_6h': l[6], 'acc_12h': l[7],
                   'acc_24h': l[8], 'acc_48h': l[9], 'acc_72h': l[10], 'acc_96h': l[11],
                   'coletado_em': l[12]}
                  for l in acumulados if l[12] == ult_coleta]
        gravar(a.saida, 'cemaden.json', {
            'meta': meta('CEMADEN, pluviômetros automáticos de Guaratinguetá (retroativo '
                         'jan/2020–nov/2026 + acumulados correntes)',
                         '2020-01 a ' + (max((l[0] for est in h_cem['estacoes'].values()
                                              for l in est['dados_diario']), default='')),
                         f'{total_cem} dias-estação',
                         'Cobertura varia por estação e ano; soma anual só comparável junto '
                         'com a contagem de leituras. Horários correntes em UTC na fonte. '
                         'Diário de dez/2026 em diante derivado das janelas acc24h/48h/'
                         '72h/96h dos acumulados correntes (origem acc24h_janela no '
                         'histórico e preservada em serie_diaria[3]): janela de 24h '
                         'mais próxima da fronteira do dia '
                         'local, deslocamento <= 6h — estimativa rotulada, não medição '
                         'horária somada. QC pluviométrico (bloco qc de cada '
                         "estação): mês/ano com qualidade='suspeito' mantém o "
                         'bruto em serie_diaria/meses/anos, com '
                         'total_excluindo_meses_suspeitos_mm e '
                         'maior_dia_sem_suspeitos_mm como variantes sem o '
                         'trecho suspeito.'),
            'estacoes': cem_out, 'coordenadas': coords, 'acumulados_atuais': atuais})
    except Exception as e:  # bloco isolado: segue a rodada
        FALHAS.append('CEMADEN')
        print('[BLOCO FALHOU] CEMADEN: '
              f'{type(e).__name__}: {e}; snapshot existente '
              'mantido, outros blocos seguem.', flush=True)

    # ---------- RIOS ----------
    try:
        h_rios = hist('rios-ana.json')

        def serie_rio(chave, nome, fonte, ressalva, tem_chuva=False,
                      leituras_esperadas=96):
            serie = h_rios['series'][chave]
            rs = []
            for l in serie['dados']:
                r = {'data': l[0], 'nivel_medio': l[1], 'nivel_max': l[2],
                     'nivel_min': l[3], 'vazao_media': l[4], 'vazao_max': l[5]}
                if tem_chuva:
                    r['chuva_mm'] = l[6]
                    r['leituras'] = l[7]
                else:
                    r['leituras'] = l[6]
                r['parcial'] = (r['leituras'] or 0) < leituras_esperadas
                rs.append(r)
            niveis = [r['nivel_medio'] for r in rs]
            vazoes = [r['vazao_media'] for r in rs]
            ult_r = rs[-1]
            mesmo_mes = [r['vazao_media'] for r in rs
                         if int(r['data'][5:7]) == int(ult_r['data'][5:7])]
            # Salto de datum: patamar novo sem vazão correspondente não é
            # rio secando/cheia — é troca provável de régua/sensor. Enquanto
            # o nível atual estiver no patamar pós-salto, a qualidade é
            # suspeita, a ressalva vai no snapshot e o percentil de nível
            # NÃO sai limpo (null; o valor cru fica rotulado em qualidade).
            saltos = detectar_saltos_datum(
                [(r['data'], r['nivel_medio'], r['vazao_media']) for r in rs])
            salto_ativo = None
            for salto in saltos:
                if ult_r['nivel_medio'] is not None and abs(
                        ult_r['nivel_medio'] - salto['de_cm']) >= 100:
                    salto_ativo = salto
            percentil_nivel = percentil_de(ult_r['nivel_medio'], niveis)
            if salto_ativo:
                qualidade = {
                    'status': 'suspeita_salto_datum',
                    'saltos_detectados': saltos,
                    'ressalva': (f"Nível mudou de {salto_ativo['de_cm']} cm em "
                                 f"{salto_ativo['de_data']} para "
                                 f"{salto_ativo['para_cm']} cm em "
                                 f"{salto_ativo['para_data']} sem vazão "
                                 f"correspondente: provável troca de régua/sensor "
                                 f"(datum), não variação do rio. Percentil de "
                                 f"nível suspenso até a fonte confirmar o datum."),
                    'nivel_percentil_sem_ressalva': percentil_nivel}
                ressalva = ressalva + ' ' + qualidade['ressalva']
                ult_r = {**ult_r, 'qualidade_suspeita': True,
                         'ressalva_qualidade': qualidade['ressalva']}
                percentil_nivel = None
            else:
                qualidade = {'status': 'ok', 'saltos_detectados': saltos}
                ult_r = {**ult_r, 'qualidade_suspeita': False}
            return {'nome': nome,
                    'meta': meta(fonte, f"{rs[0]['data']} a {ult_r['data']}",
                                 f'{len(rs)} dias', ressalva),
                    'atual': ult_r,
                    'qualidade': qualidade,
                    'nivel_cm': resumo(niveis), 'vazao_m3s': resumo(vazoes),
                    'vazao_percentil_geral': percentil_de(ult_r['vazao_media'], vazoes),
                    'vazao_percentil_mes': percentil_de(ult_r['vazao_media'], mesmo_mes),
                    'nivel_percentil_geral': percentil_nivel,
                    'maiores_vazoes': sorted(rs, key=lambda r: -(r['vazao_media'] or 0))[:15],
                    'serie': [[r['data'],
                               round(r['nivel_medio'], 1) if r['nivel_medio'] is not None else None,
                               round(r['vazao_media'], 1) if r['vazao_media'] is not None else None]
                              for r in rs]}

        paraiba = serie_rio('paraiba', 'Rio Paraíba do Sul — ANA 58204000',
                            'ANA, estação telemétrica 58204000',
                            'Nível em cm na régua da estação; vazão da curva-chave da ANA.')
        piagui = serie_rio('piagui', 'Rio Piagui — ANA 58212150 (PCH Lavrinhas)',
                           'ANA, estação telemétrica 58212150',
                           'Série desde 2024; conferir buracos antes de comparar anos.',
                           tem_chuva=True, leituras_esperadas=48)
        h_sibh = hist('sibh.json')
        sibh = {}
        for pref, nome, extra in [
                ('2D-067', 'Barragem dos Mottas (Aparecida)',
                 'Cota em m; extravasamento em 582,14 m (API SIBH). Telemetria desde '
                 'mai/2025; até 2025-07-31 a API devolvia nível em cm sem datum de '
                 'cota conhecido — esses dias ficam null na série de cota, não '
                 'convertidos por chute.'),
                ('2D-006', 'Rio Paraíba do Sul — Rio Comprido',
                 'Nível em cm na régua do posto; segunda régua independente do Paraíba.'),
                ('D2-088', 'Pluviômetro Rio Comprido',
                 'Chuva diária do posto; série esparsa, 2025 incompleto.')]:
            serie = h_sibh['series'].get(pref)
            if not serie or not serie['dados']:
                continue
            rs = [{'data': l[0], 'valor': l[1], 'valor_max': l[2],
                   'valor_min': l[3], 'leituras': l[4]} for l in serie['dados']]

            def converter(v, pref=pref):
                # Correção de unidade dos Mottas: só valor > 10000 é cota em cm.
                if v is None:
                    return None
                if pref == '2D-067':
                    return round(v / 100, 2) if v > 10000 else None
                return round(v, 2)

            convertidos = [converter(r['valor']) for r in rs]
            ult_r = rs[-1]
            sibh[pref] = {
                'nome': nome,
                'meta': meta('SP Águas (ex-DAEE), SIBH',
                             f"{rs[0]['data']} a {rs[-1]['data']}",
                             f'{len(rs)} dias', extra),
                # 1 leitura no dia = dia parcial (Mottas 27/12/2026:
                # mín=máx=média de uma leitura só, sem marcação na v1.5)
                'atual': {**ult_r, 'valor_convertido': converter(ult_r['valor']),
                          'max_convertido': converter(ult_r['valor_max']),
                          'parcial': (ult_r['leituras'] or 0) <= 1,
                          'ressalva_parcial': (
                              'Dia parcial: uma única leitura no dia '
                              '(mínimo = máximo = média).'
                              if (ult_r['leituras'] or 0) <= 1 else None)},
                'resumo': resumo(convertidos),
                'percentil_atual': percentil_de(converter(ult_r['valor']), convertidos),
                'serie': [[r['data'], converter(r['valor']),
                           converter(r['valor_max'])] for r in rs]}
        if '2D-067' in sibh and sibh['2D-067']['atual']['max_convertido'] is not None:
            sibh['2D-067']['cota_extravasamento_m'] = 582.14
            sibh['2D-067']['distancia_extravasamento_m'] = round(
                582.14 - sibh['2D-067']['atual']['max_convertido'], 2)
        gravar(a.saida, 'rios.json', {'paraiba': paraiba, 'piagui': piagui, 'sibh': sibh})
    except Exception as e:  # bloco isolado: segue a rodada
        FALHAS.append('RIOS')
        print('[BLOCO FALHOU] RIOS: '
              f'{type(e).__name__}: {e}; snapshot existente '
              'mantido, outros blocos seguem.', flush=True)

    # ---------- RESERVATÓRIOS ONS ----------
    try:
        h_ons = hist('reservatorios-ons.json')
        rotulo = {'PARAIBUNA': 'Paraibuna', 'SANTA BRANCA': 'Santa Branca',
                  'JAGUARI': 'Jaguari', 'FUNIL': 'Funil (jusante)'}
        reserv = {}
        for nome in ('PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'):
            rs = [{'data': l[0], 'nivel_montante': l[1], 'volume_util_pct': l[2],
                   'vazao_afluente': l[3], 'vazao_defluente': l[4],
                   'vazao_turbinada': l[5], 'vazao_vertida': l[6]}
                  for l in h_ons['series'][nome]['dados']]
            ult_r = rs[-1]
            mesmo_dia = [r['volume_util_pct'] for r in rs
                         if r['data'][5:] == ult_r['data'][5:] and r['data'] < ult_r['data']]
            mensal = defaultdict(list)
            for r in rs:
                mensal[r['data'][:7]].append(r['volume_util_pct'])
            reserv[nome] = {
                'nome': rotulo[nome], 'montante_de_guaratingueta': nome != 'FUNIL',
                'atual': ult_r,
                'volume_resumo': resumo([r['volume_util_pct'] for r in rs]),
                'volume_mesmo_dia_anos_anteriores': resumo(mesmo_dia),
                'defluencia_resumo': resumo([r['vazao_defluente'] for r in rs]),
                'serie_diaria_2024_hoje': [[r['data'], r['volume_util_pct'],
                                            r['vazao_defluente'], r['vazao_vertida']]
                                           for r in rs if r['data'] >= '2024-01-01'],
                'serie_mensal': [[m, round(statistics.mean([x for x in v if x is not None]), 1)]
                                 for m, v in sorted(mensal.items())
                                 if any(x is not None for x in v)]}
        defl = defaultdict(float)
        for nome in ('SANTA BRANCA', 'JAGUARI'):
            for l in h_ons['series'][nome]['dados']:
                if l[4] is not None:
                    defl[l[0]] += l[4]
        vaz = {l[0]: l[4] for l in h_rios['series']['paraiba']['dados']}
        correl = []
        for lag in range(0, 8):
            pares = [(v, vaz[str(d(k) + timedelta(days=lag))]) for k, v in defl.items()
                     if str(d(k) + timedelta(days=lag)) in vaz
                     and vaz[str(d(k) + timedelta(days=lag))] is not None]
            if len(pares) > 30:
                xs = [p[0] for p in pares]
                ys = [p[1] for p in pares]
                mx, my = statistics.mean(xs), statistics.mean(ys)
                num = sum((x - mx) * (y - my) for x, y in pares)
                den = math.sqrt(sum((x - mx) ** 2 for x in xs)
                                * sum((y - my) ** 2 for y in ys))
                correl.append({'defasagem_dias': lag,
                               'r': round(num / den, 3) if den else None, 'n': len(pares)})
        gravar(a.saida, 'reservatorios.json', {
            'meta': meta('ONS, dados abertos (base diária consistida, publicada com um dia '
                         'de atraso)',
                         '2015-01-01 a ' + reserv['PARAIBUNA']['atual']['data'],
                         '4 reservatórios do eixo principal',
                         'Montante de Guaratinguetá: Paraibuna, Santa Branca e Jaguari. '
                         'Funil é jusante; a liberação dele não chega à cidade. Na base '
                         'horária as vazões de Santa Branca vêm zeradas desde mai/2026; '
                         'aqui usa-se a base diária.'),
            'reservatorios': reserv,
            'correlacao_defluencia_vazao_guaratingueta': correl,
            'leitura': 'Correlação máxima com defasagem de 3–4 dias e fraca: a vazão em '
                       'Guaratinguetá é dominada pela bacia incremental (chuva local e '
                       'afluentes Piagui, Guaratinguetá, Mottas). A defluência de montante '
                       'compõe a vazão de base; mudança de patamar de operação, como '
                       'vertimento grande, chega amortecida em 3–4 dias.'})
    except Exception as e:  # bloco isolado: segue a rodada
        FALHAS.append('RESERVATÓRIOS ONS')
        print('[BLOCO FALHOU] RESERVATÓRIOS ONS: '
              f'{type(e).__name__}: {e}; snapshot existente '
              'mantido, outros blocos seguem.', flush=True)

    # ---------- ALERTAS E DESASTRES ----------
    try:
        h_inmet = hist('inmet-avisos.json')
        h_ref = hist('referencias.json')
        inmet = [{'codigo': r['codigo'], 'descricao': r['descricao'],
                  'severidade': r['severidade'], 'cor': r['cor'],
                  'inicio': r['inicio'], 'fim': r['fim'],
                  'riscos': r['riscos'], 'instrucoes': r['instrucoes'],
                  'emitido_em': r['emitido_em'],
                  'encerrado': 1 if r.get('encerrado') else 0}
                 for r in sorted(h_inmet['avisos'], key=lambda r: r['inicio'])]
        agora = datetime.now(timezone(timedelta(hours=-3)))
        # Vigentes E futuros conhecidos (fim >= agora): quem filtra o que
        # está vigente no instante da exibição é o navegador, por
        # inicio/fim. parse_dt_brt converte UTC de verdade (Z/offset) para
        # BRT e lê inicio/fim sem fuso como horário local — remover o Z sem
        # converter deslocava a janela em 3 h (auditoria 1/2).
        # encerrado=1 sai dos vigentes mesmo com fim futuro (aviso
        # substituído pela fonte; auditoria v1.5, item 4)
        vigentes = [r for r in inmet
                    if not r.get('encerrado')
                    and parse_dt_brt(r['fim'])
                    and parse_dt_brt(r['fim']) >= agora]
        celular = [{**r, 'tipo': normalizar_tipo_desastre(r.get('tipo'))}
                   for r in h_ref['defesa_civil']]
        atlas = [{**r, 'tipo_desastre': normalizar_tipo_desastre(
                      r.get('tipo_desastre'))}
                 for r in h_ref['atlas']]
        gravar(a.saida, 'alertas.json', {
            'meta': meta('INMET (avisos que abrangem o geocode 3518404), Defesa Civil '
                         '(SMS 40199), CEMADEN (alertas ativos), Atlas Digital de '
                         'Desastres Sedec/MIDR (S2iD)',
                         'INMET abr–dez/2026; SMS out–dez/2026; Atlas 2006–2024',
                         f"{len(inmet)} avisos INMET, {len(celular)} SMS, "
                         f"{len(atlas)} registros Atlas",
                         'INMET nov–dez/2026 completos (backfill RadarAlerta); abr–out/2026 '
                         'é amostra de snapshots, não total do período. SMS só desde '
                         '22/10/2026. Registro no Atlas depende de informe/decreto '
                         'municipal; ausência não prova ausência de evento.'),
            'inmet_vigentes': vigentes,
            'inmet_criterio': 'vigentes e futuros conhecidos (fim >= geração '
                              'do snapshot, encerrado=0); o navegador filtra '
                              'inicio/fim em BRT ao exibir — aviso vencido ou '
                              'encerrado não é vigente e aviso futuro entra '
                              'quando a vigência começa',
            'inmet_vigentes_na_geracao': sorted(
                r['codigo'] for r in vigentes
                if parse_dt_brt(r['inicio'])
                and parse_dt_brt(r['inicio']) <= agora),
            'inmet_todos': inmet,
            'inmet_por_fenomeno_severidade': [
                {'fenomeno': k[0], 'severidade': k[1], 'n': v} for k, v in
                Counter((r['descricao'], r['severidade']) for r in inmet).most_common()],
            'inmet_por_mes': [{'mes': k, 'n': v} for k, v in
                              sorted(Counter(str(r['inicio'])[:7] for r in inmet).items())],
            'defesa_civil': celular,
            'defesa_civil_por_tipo': [{'tipo': k, 'n': v} for k, v in
                                      Counter(r['tipo'] for r in celular).most_common()],
            'cemaden_alertas_registrados': len(
                (locals().get('h_cem') or {}).get('alertas') or []),
            'atlas': atlas,
            'atlas_totais': {'registros': len(atlas),
                             'obitos': sum(r['obitos'] or 0 for r in atlas),
                             'desabrigados': sum(r['desabrigados'] or 0 for r in atlas),
                             'desalojados': sum(r['desalojados'] or 0 for r in atlas),
                             'por_tipo': [{'tipo': k, 'n': v} for k, v in
                                          Counter(r['tipo_desastre']
                                                  for r in atlas).most_common()]}})
    except Exception as e:  # bloco isolado: segue a rodada
        FALHAS.append('ALERTAS E DESASTRES')
        print('[BLOCO FALHOU] ALERTAS E DESASTRES: '
              f'{type(e).__name__}: {e}; snapshot existente '
              'mantido, outros blocos seguem.', flush=True)

    # ---------- CLIMA / AMBIENTE ----------
    try:
        h_era5 = hist('era5.json')
        era5 = linhas_dict(['data', 'temp_max', 'temp_min', 'temp_media',
                            'umidade_media', 'vento_max_kmh', 'radiacao_mj_m2',
                            'chuva_modelo_mm'], h_era5['dados'])
        era5_mes = defaultdict(list)
        for r in era5:
            era5_mes[int(r['data'][5:7])].append(r)
        h_oni = hist('oni.json')
        oni = [{'temporada': l[0], 'ano': l[1], 'oni': l[2], 'fase': l[3]}
               for l in h_oni['dados']]
        h_cetesb = hist('cetesb-ar.json')
        h_inpe = hist('inpe-focos.json')
        focos_limpos = [limpar_foco(f) for f in h_inpe['focos']]
        h_prev = hist('previsoes.json')
        gravar(a.saida, 'clima.json', {
            'meta': meta('ERA5 via Open-Meteo Archive (reanálise, modelo); NOAA/CPC ONI; '
                         'CETESB; INPE/BDQueimadas; CPTEC/INPE e INMET (previsões guardadas)',
                         f"ERA5 {era5[0]['data']} a {era5[-1]['data']}; ONI desde 1950",
                         f"{len(era5)} dias ERA5",
                         'ERA5 é modelo, não estação; chuva oficial é ANA/CEMADEN. Não há '
                         'estação meteorológica pública no município. Foco de queimada é '
                         'pixel quente, não área queimada. Boletim CETESB pode vir '
                         'defasado de 1–2 dias.'),
            'era5_atual': era5[-1], 'era5_ultimos_90d': era5[-90:],
            'era5_climatologia_mensal': [
                {'mes': m,
                 'temp_max_media': round(statistics.mean(
                     [r['temp_max'] for r in rs if r['temp_max'] is not None]), 1),
                 'temp_min_media': round(statistics.mean(
                     [r['temp_min'] for r in rs if r['temp_min'] is not None]), 1),
                 'umidade_media': round(statistics.mean(
                     [r['umidade_media'] for r in rs if r['umidade_media'] is not None]), 1),
                 'vento_max_medio': round(statistics.mean(
                     [r['vento_max_kmh'] for r in rs if r['vento_max_kmh'] is not None]), 1),
                 'n': len(rs)} for m, rs in sorted(era5_mes.items())],
            'era5_extremos': {
                'maior_temp_max': max(era5, key=lambda r: r['temp_max'] or -99),
                'menor_temp_min': min(era5, key=lambda r: r['temp_min']
                                      if r['temp_min'] is not None else 99),
                'maior_vento': max(era5, key=lambda r: r['vento_max_kmh'] or 0)},
            'oni_recente': oni[-24:], 'oni_atual': oni[-1],
            'qualidade_ar': [{'estacao': h_cetesb.get('estacao', 'Guaratinguetá'),
                              'data_hora': l[0], 'indice': l[1], 'poluente': l[2],
                              'coletado_em': l[3]} for l in h_cetesb['dados']],
            'queimadas': focos_limpos,
            'queimadas_resumo': resumo_focos(focos_limpos),
            'previsao_cptec': h_prev['cptec'],
            'previsao_inmet': h_prev['inmet']})
    except Exception as e:  # bloco isolado: segue a rodada
        FALHAS.append('CLIMA / AMBIENTE')
        print('[BLOCO FALHOU] CLIMA / AMBIENTE: '
              f'{type(e).__name__}: {e}; snapshot existente '
              'mantido, outros blocos seguem.', flush=True)

    # ---------- TERRITÓRIO ----------
    try:
        if 'h_ref' not in locals():
            h_ref = hist('referencias.json')
        classes = h_ref['mapbiomas']
        gravar(a.saida, 'territorio.json', {
            'meta': meta('MapBiomas Coleção 11 (1985–2025); IBGE/SIDRA população e PIB; '
                         'IPVS/SEADE 2022; FBDS APP e hidrografia',
                         '1985–2025', f'{len(classes)} classes MapBiomas',
                         'MapBiomas é classificação de imagem de satélite, com erro próprio '
                         'por classe. IPVS é retrato de 2022 por setor, aqui agregado ao '
                         'município.'),
            'mapbiomas': classes,
            'contexto_municipal': h_ref['contexto_municipal'],
            'ipvs_2022': h_ref['ipvs_2022'],
            'fbds': h_ref['fbds']})
    except Exception as e:  # bloco isolado: segue a rodada
        FALHAS.append('TERRITÓRIO')
        print('[BLOCO FALHOU] TERRITÓRIO: '
              f'{type(e).__name__}: {e}; snapshot existente '
              'mantido, outros blocos seguem.', flush=True)

    # ---------- FINANÇAS ----------
    try:
        # Pipeline v1.6: financas.json derivado dos históricos
        # (Siconfi + BCB + IBGE em referencias), estrutura genérica
        # rreo/rgf/dca sem chave fixa de bimestre. Histórico ausente
        # vira lacuna/bloco pulado, nunca número inventado.
        def hist_opcional(nome):
            try:
                return hist(nome)
            except Exception:
                return None
        financas_obj = financas_mod.gerar_financas(
            hist_opcional('siconfi.json'), hist_opcional('bcb.json'),
            hist_opcional('referencias.json'), VERSAO, AGORA)
        if financas_obj is None:
            FALHAS.append('FINANÇAS (sem base Siconfi)')
        else:
            gravar(a.saida, 'financas.json', financas_obj)
    except Exception as e:  # bloco isolado: segue a rodada
        FALHAS.append('FINANÇAS')
        print('[BLOCO FALHOU] FINANÇAS: '
              f'{type(e).__name__}: {e}; snapshot existente '
              'mantido, outros blocos seguem.', flush=True)

    # ---------- CATÁLOGO / METODOLOGIA ----------
    try:
        # Contagem tolerante: bloco que falhou entra com registros
        # null (declarado), não derruba o catálogo inteiro.
        def _n(expressao):
            try:
                return expressao()
            except Exception:
                return None
        tabelas = [
            {'tabela': 'chuva_diaria (ANA 58204000)',
             'registros': _n(lambda: len(chuva))},
            {'tabela': 'rio_paraiba_ana',
             'registros': _n(lambda: len(h_rios['series']['paraiba']['dados']))},
            {'tabela': 'rio_piagui_ana',
             'registros': _n(lambda: len(h_rios['series']['piagui']['dados']))},
            {'tabela': 'sibh_medicoes_diarias',
             'registros': _n(lambda: sum(
                 len(s['dados']) for s in h_sibh['series'].values()))},
            {'tabela': 'reservatorios_ons_diario (4 reservatórios)',
             'registros': _n(lambda: sum(
                 len(s['dados']) for s in h_ons['series'].values()))},
            {'tabela': 'cemaden_chuva_diaria',
             'registros': _n(lambda: total_cem)},
            {'tabela': 'pluviometros_cemaden (acumulados 120d)',
             'registros': _n(lambda: len(acumulados))},
            {'tabela': 'alertas_inmet',
             'registros': _n(lambda: len(inmet))},
            {'tabela': 'alertas_cemaden',
             'registros': _n(lambda: len(h_cem['alertas']))},
            {'tabela': 'era5_diario', 'registros': _n(lambda: len(era5))},
            {'tabela': 'enso_oni', 'registros': _n(lambda: len(oni))},
            {'tabela': 'qualidade_ar_cetesb',
             'registros': _n(lambda: len(h_cetesb['dados']))},
            {'tabela': 'focos_queimadas_inpe',
             'registros': _n(lambda: len(h_inpe['focos']))},
            {'tabela': 'previsao_cptec',
             'registros': _n(lambda: len(h_prev['cptec']))},
            {'tabela': 'previsao_inmet',
             'registros': _n(lambda: len(h_prev['inmet']))},
            {'tabela': 'saeg_qualidade_mensal',
             'registros': _n(lambda: len(
                 hist('saeg-qualidade.json')['registros']))},
            {'tabela': 'desastres_atlas',
             'registros': _n(lambda: len(atlas))},
            {'tabela': 'alertas_defesa_civil_sms',
             'registros': _n(lambda: len(celular))},
        ]
        for arquivo, rotulo, chave_lista in (
                ('bcb.json', 'bcb_ipca_selic', None),
                ('siconfi.json', 'siconfi_financas_municipais', 'registros')):
            caminho_hist = os.path.join(a.historico, arquivo)
            if os.path.exists(caminho_hist):
                with open(caminho_hist, encoding='utf-8') as f:
                    conteudo = json.load(f)
                registros = (len(conteudo.get(chave_lista, [])) if chave_lista
                             else sum(len(s.get('dados', []))
                                      for s in conteudo.get('series', {}).values()))
                tabelas.append({'tabela': rotulo, 'registros': registros})
        gravar(a.saida, 'catalogo.json', {
            'meta': meta('Inventário do histórico canônico (data/historico/*.json)',
                         'gerado na data acima', f'{len(tabelas)} séries',
                         'Contagens no momento da geração do snapshot. O banco local '
                         'alertas.db guarda mais (horário ONS/CEMADEN etc.) e não é '
                         'publicado.'),
            'tabelas': tabelas})
    except Exception as e:  # bloco isolado: segue a rodada
        FALHAS.append('CATÁLOGO / METODOLOGIA')
        print('[BLOCO FALHOU] CATÁLOGO / METODOLOGIA: '
              f'{type(e).__name__}: {e}; snapshot existente '
              'mantido, outros blocos seguem.', flush=True)

    print('snapshots gerados em', a.saida)
    if RECUSAS:
        print('RECUSADOS pela trava de monotonicidade (mantidos os '
              'existentes, rodada segue):', ', '.join(RECUSAS))
    if FALHAS:
        print('BLOCOS QUE FALHARAM ISOLADOS (snapshots existentes '
              'mantidos):', ', '.join(FALHAS))
    # Exit 0 se algum snapshot foi gerado/conferido — recusa ou bloco
    # falhando não derruba a rodada nem o commit do resto (v1.6).
    # Só falha de verdade se nada pôde ser gerado.
    return 0 if GERADOS else 1


if __name__ == '__main__':
    sys.exit(main())
