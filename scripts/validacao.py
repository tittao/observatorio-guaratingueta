#!/usr/bin/env python3
"""Validação estatística do Observatório de Guaratinguetá (v1.8).

Gera data/validacao.json (estático, versionável) com quatro blocos:

1. hindcast_semaforo — regra v1.8 do semáforo de chuva/alagamento
   (chuva48 10/30/60 mm; bônus +1 de solo saturado — ANA >300 mm/30d ou
   >150 mm/15d — e +1 de CEMADEN >=30 mm/72h, ambos SÓ com chuva
   relevante, piso chuva48 >=10 mm) reaplicada dia a dia em 2019–2026,
   usando a chuva ANA OBSERVADA como proxy declarada da previsão.
   Contra os eventos reais registrados: 13 do Atlas de Desastres
   (referencias.json), a inundação do Jardim Tamandaré de fev/2024
   (PLANCON, sem dia exato) e os episódios oficiais de nov–dez/2026.
   Matriz de confusão para nível >=2 (laranja+), POD/FAR/CSI, % de dias
   por cor e sensibilidade dos limiares a ±15%.
2. era5_x_ana / openmeteo_x_ana — viés/MAE/RMSE/correlação da chuva do
   modelo contra a ANA 58204000 (diário e mensal) e das previsões
   Open-Meteo guardadas em previsoes.json (se houver pares suficientes).
3. defluencia_x_vazao — correlação defluência de montante (Santa
   Branca + Jaguari, ONS; Paraibuna passa por Santa Branca) × vazão do Paraíba em Guaratinguetá
   (ANA 58204000), defasagens 0–7 dias, bruta e pré-branqueada
   (resíduos AR1), estratificada com/sem vertimento.
4. qc — detecção de períodos suspeitos nas séries de chuva (ANA e
   CEMADEN) por razão mensal contra estações de referência, sequência
   seca longa com referência chuvosa e lacunas; auditoria dos períodos
   nomeados; impacto antes/depois em sequência seca, climatologia
   out–nov, acumulados, ERA5×ANA e no próprio hindcast.

Entradas: data/historico/*.json (chuva-ana, cemaden, era5, referencias,
previsoes, rios-ana, reservatorios-ons) + snapshots data/chuva.json,
data/cemaden.json e data/reservatorios.json (conferência cruzada).
Saída: data/validacao.json. Uso: python3 scripts/validacao.py
Somente biblioteca padrão. Não altera app.js nem outros scripts.

Regras da casa: vazio é sem leitura (null), nunca zero; zero gravado é
zero medido — exceto quando o QC demonstra subregistro, caso em que o
período é sinalizado como suspeito, nunca corrigido por chute.
"""
import json
import math
import os
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'scripts', 'coletores'))
try:
    from comum import VERSAO  # carimbo único (v1.8 Beta)
except Exception:  # pragma: no cover - validacao roda mesmo sem coletores
    VERSAO = 'v1.8 Beta'

BRT = timezone(timedelta(hours=-3))
AGORA = datetime.now(BRT).isoformat(timespec='seconds')
HIST = os.path.join(RAIZ, 'data', 'historico')
DATA = os.path.join(RAIZ, 'data')

# --- Regra v1.8 (assets/js/app.js, niveisDoDia) ---------------------------
LIMIARES_CHUVA48 = (10.0, 30.0, 60.0)   # verde/amarelo/laranja/vermelho
PISO_CHUVA_RELEVANTE = 10.0             # bônus só com chuva48 >= piso
SOLO30_LIMIAR = 300.0                   # > 300 mm em 30 dias
SOLO15_LIMIAR = 150.0                   # > 150 mm em 15 dias
CEM72_LIMIAR = 30.0                     # >= 30 mm em 72 h (maior estação)
CORES = ('verde', 'amarelo', 'laranja', 'vermelho')

# Episódios oficiais datados fora do Atlas. Fonte: bloco
# temas/alagamentos de data/indicadores.json (captura de 24/12/2026 de
# Defesa Civil SP/Agência SP e Prefeitura). Declarados aqui como
# constantes com fonte para este script ler só historico/*.json +
# snapshots chuva/cemaden/reservatorios, sem depender do indicadores.
EPISODIOS_2026 = [
    {'data': '2026-11-20',
     'tipo': 'Extravasamento Ribeirão dos Mottas, Pedrinha e São Gonçalo',
     'fonte': 'Defesa Civil SP / Agência SP',
     'impacto': '10 famílias atingidas, 40 desalojados; Jardim Tamandaré '
                'entre os atingidos'},
    {'data': '2026-11-30',
     'tipo': 'Temporal noturno, alagamentos em vários bairros',
     'fonte': 'Prefeitura / Defesa Civil municipal',
     'impacto': '~70 mm em 1 h segundo a Defesa Civil municipal; '
                'Tamandaré entre os bairros atingidos'},
    {'data': '2026-12-07',
     'tipo': 'Erosão de margem do Ribeirão dos Motas + alagamentos',
     'fonte': 'Defesa Civil SP',
     'impacto': 'Rua Inglês de Souza, Jardim Tamandaré; 5 famílias '
                'retiradas preventivamente'},
]
TAMANDARE = {
    'data': '2024-02', 'dia_exato_registrado': False,
    'tipo': 'Inundação Jardim Tamandaré / Ribeirão dos Motas',
    'fonte': 'PLANCON Jardim Tamandaré (Defesa Civil/COMDEC, 2025)',
    'impacto': '>200 casas atingidas, 60 pessoas resgatadas de bote',
    'nota': 'A fonte registra só o mês (fevereiro de 2024). Possível '
            'correspondência com o registro Atlas de 22/02/2024, não '
            'confirmada: os dois NÃO são fundidos nem contados como '
            'dois eventos na matriz de confusão.',
}
# Períodos suspeitos nomeados para auditoria no bloco QC.
NOMEADOS_QC = [
    ('ANA 58204000', '2019-09', '2019-11',
     'ANA set–nov/2019: sequência seca de 81 dias atravessando o início '
     'da estação chuvosa'),
    ('Parque Santa Luzia', '2021-12', '2022-03',
     'Santa Luzia dez/2021–mar/2022'),
    ('Jardim São Benedito', '2024-02', '2024-02',
     'São Benedito fev/2024 (mês do evento do Tamandaré/Atlas)'),
    ('Jardim São Benedito', '2026-11', '2026-11',
     'São Benedito nov/2026 (mês dos extravasamentos)'),
    ('Jardim Esperança', '2026-01', '2026-11',
     'Esperança ao longo de 2026'),
]
ANA_SUSPEITO = ('2019-09-05', '2019-11-24')  # sequência zero de 81 dias


def carregar(caminho):
    with open(caminho, encoding='utf-8') as f:
        return json.load(f)


def r(x, n=3):
    return None if x is None else round(float(x), n)


def d(s):
    return date.fromisoformat(s)


def iso(dt):
    return dt.isoformat()


def soma_janela(serie, fim, n_dias):
    """Soma dos n_dias terminando em `fim` (inclusive).

    Devolve (soma_dos_dias_com_leitura, dias_com_leitura). Dia sem
    leitura não entra na soma nem vira zero; quem chama decide a
    cobertura mínima aceitável.
    """
    total, conta = 0.0, 0
    for i in range(n_dias):
        v = serie.get(iso(fim - timedelta(days=i)))
        if v is not None:
            total += v
            conta += 1
    return total, conta


def media(xs):
    return sum(xs) / len(xs) if xs else None


def pearson(pares):
    """Correlação de Pearson de lista de (x, y); None se degenerada."""
    n = len(pares)
    if n < 3:
        return None
    mx = media([p[0] for p in pares])
    my = media([p[1] for p in pares])
    sxy = sum((x - mx) * (y - my) for x, y in pares)
    sxx = sum((x - mx) ** 2 for x, _ in pares)
    syy = sum((y - my) ** 2 for _, y in pares)
    if sxx <= 0 or syy <= 0:
        return None
    return sxy / math.sqrt(sxx * syy)


def ic_fisher(rv, n):
    """IC95 aproximado de r via z de Fisher (ignora autocorrelação)."""
    if rv is None or n is None or n <= 3 or abs(rv) >= 1:
        return None
    z = math.atanh(rv)
    margem = 1.96 / math.sqrt(n - 3)
    return [r(math.tanh(z - margem)), r(math.tanh(z + margem))]


def ic_wilson(k, n):
    """IC95 de proporção (Wilson), para POD/FAR com n pequeno."""
    if not n:
        return None
    p, z = k / n, 1.96
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    margem = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [r(max(0.0, centro - margem)), r(min(1.0, centro + margem))]


def metricas_pares(pares):
    """Viés/MAE/RMSE/correlação de pares (modelo, observado)."""
    n = len(pares)
    if not n:
        return {'n': 0}
    erros = [m - o for m, o in pares]
    return {
        'n': n,
        'media_modelo': r(media([m for m, _ in pares]), 2),
        'media_observado': r(media([o for _, o in pares]), 2),
        'vies_modelo_menos_observado': r(media(erros), 3),
        'vies_relativo_pct': r(100 * sum(erros) / sum(o for _, o in pares), 1)
        if sum(o for _, o in pares) else None,
        'mae': r(media([abs(e) for e in erros]), 3),
        'rmse': r(math.sqrt(media([e * e for e in erros])), 3),
        'correlacao_pearson': r(pearson(pares)),
        'ic95_correlacao_fisher': ic_fisher(pearson(pares), n),
    }


def categoricas(pares, limiar):
    """POD/FAR/CSI de modelo >= limiar contra observado >= limiar."""
    tp = sum(1 for m, o in pares if m >= limiar and o >= limiar)
    fp = sum(1 for m, o in pares if m >= limiar and o < limiar)
    fn = sum(1 for m, o in pares if m < limiar and o >= limiar)
    tn = sum(1 for m, o in pares if m < limiar and o < limiar)
    return {'limiar_mm': limiar, 'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
            'pod': r(tp / (tp + fn)) if tp + fn else None,
            'far': r(fp / (tp + fp)) if tp + fp else None,
            'csi': r(tp / (tp + fp + fn)) if tp + fp + fn else None}


# --------------------------------------------------------------------------
# Carga das séries
# --------------------------------------------------------------------------
def carregar_series():
    ana_bruto = carregar(os.path.join(HIST, 'chuva-ana.json'))
    ana = {linha[0]: linha[1] for linha in ana_bruto['dados']}
    ana_leituras = {linha[0]: linha[2] for linha in ana_bruto['dados']}
    cem_bruto = carregar(os.path.join(HIST, 'cemaden.json'))
    cem = {nome: {linha[0]: linha[1] for linha in est['dados_diario']}
           for nome, est in cem_bruto['estacoes'].items()}
    era_bruto = carregar(os.path.join(HIST, 'era5.json'))
    i_chuva = era_bruto['colunas'].index('chuva_modelo_mm')
    era5 = {linha[0]: linha[i_chuva] for linha in era_bruto['dados']}
    ref = carregar(os.path.join(HIST, 'referencias.json'))
    prev = carregar(os.path.join(HIST, 'previsoes.json'))
    rios = carregar(os.path.join(HIST, 'rios-ana.json'))
    par = rios['series']['paraiba']
    i_vaz = par['colunas'].index('vazao_media_m3s')
    vazao = {linha[0]: linha[i_vaz] for linha in par['dados']}
    ons = carregar(os.path.join(HIST, 'reservatorios-ons.json'))
    snap_chuva = carregar(os.path.join(DATA, 'chuva.json'))
    snap_cem = carregar(os.path.join(DATA, 'cemaden.json'))
    snap_res = carregar(os.path.join(DATA, 'reservatorios.json'))
    return {'ana': ana, 'ana_leituras': ana_leituras,
            'normais': ana_bruto.get('normais', []), 'cem': cem,
            'era5': era5, 'atlas': ref.get('atlas', []), 'prev': prev,
            'vazao': vazao, 'ons': ons, 'snap_chuva': snap_chuva,
            'snap_cem': snap_cem, 'snap_res': snap_res}


# --------------------------------------------------------------------------
# 1) Hindcast do semáforo
# --------------------------------------------------------------------------
def nivel_dia(dia, s, fator=1.0, cem_excluidos=frozenset(),
              condicional=True):
    """Nível (chuva, alagamento) da janela de 48 h que começa em `dia`.

    Proxy declarada: chuva48 = ANA observada de dia + dia+1 no lugar da
    previsão. Solo (30d/15d) e CEMADEN 72 h são antecedentes estritos
    (terminam em dia-1), sem vazar a janela avaliada. Devolve None se
    a janela ou o solo não têm cobertura mínima.
    """
    ana, cem = s['ana'], s['cem']
    c0, c1 = ana.get(iso(dia)), ana.get(iso(dia + timedelta(days=1)))
    if c0 is None or c1 is None:
        return None
    chuva48 = c0 + c1
    ant = dia - timedelta(days=1)
    solo30, n30 = soma_janela(ana, ant, 30)
    solo15, n15 = soma_janela(ana, ant, 15)
    if n30 < 27 or n15 < 13:  # cobertura mínima do solo: 90% / 87%
        return None
    cem72, cem_estacao = None, None
    for nome, serie in cem.items():
        if (nome, iso(dia)[:7]) in cem_excluidos:
            continue
        soma, conta = soma_janela(serie, ant, 3)
        if conta == 3 and (cem72 is None or soma > cem72):
            cem72, cem_estacao = soma, nome
    limiares = [lim * fator for lim in LIMIARES_CHUVA48]
    n_chuva = sum(1 for lim in limiares if chuva48 >= lim)
    n_alag = n_chuva
    relevante = chuva48 >= PISO_CHUVA_RELEVANTE * fator
    bonus_solo = solo30 > SOLO30_LIMIAR * fator or \
        solo15 > SOLO15_LIMIAR * fator
    bonus_cem = cem72 is not None and cem72 >= CEM72_LIMIAR * fator
    if relevante or not condicional:
        if bonus_solo and n_alag < 3:
            n_alag += 1
        if bonus_cem and n_alag < 3:
            n_alag += 1
    return {'data': iso(dia), 'chuva48_mm': r(chuva48, 1),
            'solo30_mm': r(solo30, 1), 'solo15_mm': r(solo15, 1),
            'cem72_max_mm': r(cem72, 1), 'cem72_estacao': cem_estacao,
            'nivel_chuva': n_chuva, 'nivel_alagamento': n_alag,
            'bonus_solo_disponivel': bonus_solo,
            'bonus_cemaden_disponivel': bonus_cem,
            'chuva_relevante': relevante}


def serie_hindcast(s, fator=1.0, cem_excluidos=frozenset(),
                   condicional=True):
    """Todos os dias avaliáveis de 2019-01-01 ao fim da série ANA."""
    fim_ana = max(k for k, v in s['ana'].items() if v is not None)
    dia, ultimo = date(2019, 1, 1), d(fim_ana) - timedelta(days=1)
    dias = []
    while dia <= ultimo:
        nivel = nivel_dia(dia, s, fator, cem_excluidos, condicional)
        if nivel is not None:
            dias.append(nivel)
        dia += timedelta(days=1)
    return dias


def matriz_confusao(dias, eventos_datados):
    """Nível de alagamento >=2 (laranja+) × evento na janela de 48 h.

    Dia-janela D é positivo observado se algum evento datado cai em
    [D, D+1] — é o produto que o semáforo entrega (janela de 48 h
    emitida todo dia), então cada evento gera até 2 janelas positivas.
    """
    datas_evento = {e['data'] for e in eventos_datados}
    tp = fp = fn = tn = 0
    for dia in dias:
        janela = {dia['data'], iso(d(dia['data']) + timedelta(days=1))}
        observado = bool(janela & datas_evento)
        previsto = dia['nivel_alagamento'] >= 2
        if previsto and observado:
            tp += 1
        elif previsto:
            fp += 1
        elif observado:
            fn += 1
        else:
            tn += 1
    return {
        'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
        'pod_probabilidade_deteccao': r(tp / (tp + fn)) if tp + fn else None,
        'pod_ic95_wilson': ic_wilson(tp, tp + fn),
        'far_razao_falso_alarme': r(fp / (tp + fp)) if tp + fp else None,
        'far_ic95_wilson': ic_wilson(fp, tp + fp),
        'csi_indice_sucesso_critico': r(tp / (tp + fp + fn))
        if tp + fp + fn else None,
        'pofd_prob_falso_alarme_dia_sem_evento': r(fp / (fp + tn), 4)
        if fp + tn else None,
        'vies_frequencia_alertas_sobre_eventos': r((tp + fp) / (tp + fn), 1)
        if tp + fn else None,
    }


def pct_cores(dias, campo):
    n = len(dias)
    conta = Counter(dia[campo] for dia in dias)
    return {CORES[i]: {'dias': conta.get(i, 0),
                       'pct': r(100 * conta.get(i, 0) / n, 2) if n else None}
            for i in range(4)}


def hindcast(s, cem_excluidos):
    atlas = sorted(s['atlas'], key=lambda e: e['data_iso'])
    inicio_ana = min(s['ana'])
    eventos_datados, detalhe_atlas = [], []
    for e in atlas:
        avaliavel = e['data_iso'] >= '2019-01-01'
        item = {'data': e['data_iso'], 'tipo': e['tipo_desastre'],
                'protocolo': e['protocolo'],
                'desabrigados': e.get('desabrigados'),
                'desalojados': e.get('desalojados'),
                'obitos': e.get('obitos'),
                'avaliavel_no_hindcast': avaliavel}
        if not avaliavel:
            item['motivo'] = ('anterior à série ANA 58204000 '
                              f'(início {inicio_ana}); sem chuva observada '
                              'para aplicar a regra')
        else:
            eventos_datados.append({'data': e['data_iso'],
                                    'tipo': e['tipo_desastre'],
                                    'fonte': 'Atlas de Desastres/S2iD'})
            item['janelas'] = janelas_evento(e['data_iso'], s)
        detalhe_atlas.append(item)
    for e in EPISODIOS_2026:
        eventos_datados.append({'data': e['data'], 'tipo': e['tipo'],
                                'fonte': e['fonte']})

    dias = serie_hindcast(s)
    matriz = matriz_confusao(dias, eventos_datados)
    por_ano = {}
    for ano in range(2019, 2027):
        do_ano = [x for x in dias if x['data'].startswith(str(ano))]
        if do_ano:
            por_ano[str(ano)] = {
                'dias_avaliaveis': len(do_ano),
                'alagamento_pct_por_cor': pct_cores(do_ano,
                                                    'nivel_alagamento'),
                'dias_laranja_ou_mais': sum(
                    1 for x in do_ano if x['nivel_alagamento'] >= 2)}
    sensibilidade = {}
    for rotulo, fator in (('limiares_menos_15pct', 0.85),
                          ('limiares_v18', 1.0),
                          ('limiares_mais_15pct', 1.15)):
        d_f = dias if fator == 1.0 else serie_hindcast(s, fator=fator)
        sensibilidade[rotulo] = {
            'fator': fator,
            'limiares_chuva48_mm': [r(lim * fator, 1)
                                    for lim in LIMIARES_CHUVA48],
            'solo30_mm': r(SOLO30_LIMIAR * fator, 0),
            'solo15_mm': r(SOLO15_LIMIAR * fator, 0),
            'cem72_mm': r(CEM72_LIMIAR * fator, 1),
            'piso_chuva_relevante_mm': r(PISO_CHUVA_RELEVANTE * fator, 1),
            'alagamento_pct_por_cor': pct_cores(d_f, 'nivel_alagamento'),
            'matriz_nivel_maior_igual_2': matriz_confusao(
                d_f, eventos_datados)}
    # Contrafactual sem a condição v1.8 (bônus mesmo em dia seco):
    dias_sem_cond = serie_hindcast(s, condicional=False)
    laranja = sum(1 for x in dias if x['nivel_alagamento'] >= 2)
    laranja_sem_cond = sum(1 for x in dias_sem_cond
                           if x['nivel_alagamento'] >= 2)
    # Variantes de QC: sem CEMADEN suspeito e sem os dias ANA suspeitos.
    dias_sem_cem_susp = serie_hindcast(s, cem_excluidos=cem_excluidos)
    mudancas = sum(1 for a, b in zip(dias, dias_sem_cem_susp)
                   if a['nivel_alagamento'] != b['nivel_alagamento'])
    dias_fora_ana_susp = [x for x in dias
                          if not ANA_SUSPEITO[0] <= x['data']
                          <= ANA_SUSPEITO[1]]
    # Tamandaré fev/2024: mês inteiro, sem fundir com o Atlas.
    fev24 = [x for x in dias if x['data'].startswith('2024-02')]
    tamandare = dict(TAMANDARE)
    tamandare['fev2024'] = {
        'chuva_ana_mes_mm': r(sum(v for k, v in s['ana'].items()
                                  if k.startswith('2024-02')
                                  and v is not None), 1),
        'maior_dia_ana': max(((v, k) for k, v in s['ana'].items()
                              if k.startswith('2024-02') and v is not None),
                             default=(None, None))[::-1],
        'dias_janela_laranja_ou_mais': sum(
            1 for x in fev24 if x['nivel_alagamento'] >= 2),
        'nivel_maximo_no_mes': max((x['nivel_alagamento'] for x in fev24),
                                   default=None),
        'janelas_20_a_22_fev': [x for x in fev24
                                if '2024-02-20' <= x['data']
                                <= '2024-02-22'],
    }
    tamandare['fev2024']['maior_dia_ana'] = {
        'data': tamandare['fev2024']['maior_dia_ana'][0],
        'mm': tamandare['fev2024']['maior_dia_ana'][1]}
    return {
        'periodo': f"{dias[0]['data']} a {dias[-1]['data']}",
        'dias_avaliaveis': len(dias),
        'dias_calendario_no_periodo': (d(dias[-1]['data'])
                                      - date(2019, 1, 1)).days + 1,
        'dias_excluidos_sem_cobertura': (d(dias[-1]['data'])
                                        - date(2019, 1, 1)).days + 1
        - len(dias),
        'nota_cobertura': 'excluídos são dias sem chuva48 ANA ou '
                          'sem cobertura mínima de solo (lacuna '
                          'ANA 2021-11-21 a 2022-04-03 e entorno); '
                          'o primeiro dia avaliável é 2019-01-02 '
                          'pela janela de solo de 30 dias',
        'dias_com_cemaden72': sum(1 for x in dias
                                  if x['cem72_max_mm'] is not None),
        'regra_aplicada': {
            'chuva48_limiares_mm': list(LIMIARES_CHUVA48),
            'bonus_solo': f'+1 se solo30 > {SOLO30_LIMIAR:.0f} mm ou '
                          f'solo15 > {SOLO15_LIMIAR:.0f} mm (ANA '
                          'antecedente, termina no dia anterior à janela)',
            'bonus_cemaden': f'+1 se maior estação CEMADEN >= '
                             f'{CEM72_LIMIAR:.0f} mm/72 h antecedentes',
            'condicao_v18': f'bônus só com chuva48 >= '
                            f'{PISO_CHUVA_RELEVANTE:.0f} mm (piso); '
                            'intensidade horária >=10 mm/h do app não '
                            'existe na série diária e não foi aplicada',
            'nao_aplicado': 'piso de aviso INMET (eleva ao mínimo da '
                            'severidade no app) fora do hindcast: a '
                            'regra validada aqui é a dos limiares de '
                            'chuva/solo/CEMADEN',
        },
        'chuva_pct_por_cor': pct_cores(dias, 'nivel_chuva'),
        'alagamento_pct_por_cor': pct_cores(dias, 'nivel_alagamento'),
        'alagamento_por_ano': por_ano,
        'eventos': {
            'atlas_total': len(atlas),
            'atlas_avaliaveis': sum(1 for x in detalhe_atlas
                                    if x['avaliavel_no_hindcast']),
            'atlas_detalhe': detalhe_atlas,
            'tamandare_fev2024': tamandare,
            'episodios_2026': [dict(e, janelas=janelas_evento(e['data'], s))
                               for e in EPISODIOS_2026],
            'eventos_datados_na_matriz': eventos_datados,
        },
        'matriz_confusao_nivel_maior_igual_2': matriz,
        'sensibilidade_limiares': sensibilidade,
        'efeito_da_condicao_v18': {
            'dias_laranja_ou_mais_com_condicao': laranja,
            'dias_laranja_ou_mais_sem_condicao_contrafactual':
                laranja_sem_cond,
            'dias_secos_que_a_condicao_impediu_de_subir':
                laranja_sem_cond - laranja,
            'leitura': 'Sem o piso de chuva relevante, solo saturado/'
                       'CEMADEN de dias passados pintaria laranja em '
                       'dia seco; a condição v1.8 remove exatamente '
                       'esses dias do alerta.',
        },
        'variantes_qc': {
            'sem_cemaden_suspeito': {
                'estacao_meses_excluidos_do_cem72': len(cem_excluidos),
                'dias_com_nivel_alterado': mudancas,
                'matriz_nivel_maior_igual_2': matriz_confusao(
                    dias_sem_cem_susp, eventos_datados),
                'alagamento_pct_por_cor': pct_cores(
                    dias_sem_cem_susp, 'nivel_alagamento'),
                'leitura': 'o CEMADEN72 usa a MAIOR estação: estação '
                           'em subregistro raramente é a maior, então '
                           'excluir os meses suspeitos quase não muda '
                           'o nível — o bônus é robusto a esse QC, '
                           'mas continua cego onde todas subregistram'},
            'sem_dias_ana_suspeitos_set_nov_2019': {
                'dias_removidos': len(dias) - len(dias_fora_ana_susp),
                'alagamento_pct_por_cor': pct_cores(
                    dias_fora_ana_susp, 'nivel_alagamento')},
        },
        'leitura': (
            f"POD={matriz['pod_probabilidade_deteccao']} sobre "
            f"{matriz['tp'] + matriz['fn']} janelas de evento "
            f"({len(eventos_datados)} eventos datados) é teto otimista: "
            'a chuva48 do hindcast é a observada, não a prevista — com '
            'previsão real parte dos acertos some. '
            f"FAR={matriz['far_razao_falso_alarme']} é teto pessimista: "
            'o registro de eventos é incompleto (Atlas sem registros '
            '2013–2024 exceto 22/02/2024; sem série pública da Defesa '
            'Civil municipal), então muito "falso alarme" é dia de '
            'chuva forte sem ocorrência registrada, não necessariamente '
            'sem alagamento. O número utilizável é a frequência de '
            'alerta: laranja+ em '
            f"{pct_cores(dias, 'nivel_alagamento')['laranja']['pct'] + pct_cores(dias, 'nivel_alagamento')['vermelho']['pct']:.2f}% "
            'dos dias avaliáveis.'),
    }


def janelas_evento(data_evento, s):
    """Níveis das janelas que começam na véspera e no dia do evento."""
    saida = []
    for desloc in (-1, 0):
        dia = d(data_evento) + timedelta(days=desloc)
        nivel = nivel_dia(dia, s)
        saida.append(nivel if nivel is not None else
                     {'data': iso(dia), 'nivel_alagamento': None,
                      'motivo': 'sem cobertura ANA/solo para a janela'})
    return saida


# --------------------------------------------------------------------------
# 2) ERA5 × ANA e Open-Meteo × ANA
# --------------------------------------------------------------------------
def era5_x_ana(s):
    pares, pares_sem_susp, pares_completos = [], [], []
    por_ano = defaultdict(list)
    for data_iso, observado in sorted(s['ana'].items()):
        modelo = s['era5'].get(data_iso)
        if observado is None or modelo is None:
            continue
        par = (modelo, observado)
        pares.append(par)
        por_ano[data_iso[:4]].append(par)
        if not ANA_SUSPEITO[0] <= data_iso <= ANA_SUSPEITO[1]:
            pares_sem_susp.append(par)
        if (s['ana_leituras'].get(data_iso) or 0) >= 77:
            pares_completos.append(par)
    faixas = []
    for rotulo, teste in (('ANA = 0', lambda o: o == 0),
                          ('0 < ANA <= 10', lambda o: 0 < o <= 10),
                          ('10 < ANA <= 25', lambda o: 10 < o <= 25),
                          ('25 < ANA <= 50', lambda o: 25 < o <= 50),
                          ('ANA > 50', lambda o: o > 50)):
        sub = [p for p in pares if teste(p[1])]
        faixas.append(dict(faixa=rotulo, **metricas_pares(sub)))
    # Mensal: somas sobre os dias pareados do mês, >=25 dias pareados
    # (mesma régua v1.8 de mês publicável), modelo e observado nos
    # mesmos dias para a falta da ANA não virar viés do modelo.
    meses = defaultdict(list)
    for data_iso, observado in sorted(s['ana'].items()):
        modelo = s['era5'].get(data_iso)
        if observado is not None and modelo is not None:
            meses[data_iso[:7]].append((modelo, observado))
    pares_mes = [(sum(m for m, _ in v), sum(o for _, o in v))
                 for _, v in sorted(meses.items()) if len(v) >= 25]
    return {
        'diario': dict(metricas_pares(pares),
                       periodo=f"{min(s['ana'])} a {max(s['ana'])}"),
        'diario_sem_ana_suspeito_set_nov_2019':
            metricas_pares(pares_sem_susp),
        'diario_so_ana_com_77_ou_mais_leituras':
            metricas_pares(pares_completos),
        'diario_por_ano': {ano: metricas_pares(v)
                           for ano, v in sorted(por_ano.items())},
        'diario_por_faixa_ana': faixas,
        'diario_categorico': [categoricas(pares, lim)
                              for lim in (1, 10, 25, 50)],
        'mensal': dict(metricas_pares(pares_mes),
                       criterio='meses com >=25 dias pareados; somas de '
                                'modelo e ANA sobre os mesmos dias'),
        'leitura': 'Em 2019 o r diário cai para '
                   f"{por_ano['2019'] and metricas_pares(por_ano['2019'])['correlacao_pearson']} "
                   'por causa dos zeros suspeitos da ANA '
                   'set–nov/2019 (ver QC). ERA5 é reanálise '
                   '(modelo), não estação: serve para '
                   'temperatura/contexto e como referência de QC; a '
                   'chuva oficial continua ANA/CEMADEN. Viés e MAE '
                   'diários mostram o erro típico de um dia; o mensal '
                   'mostra se o modelo acerta o volume do mês.',
    }


def openmeteo_x_ana(s):
    registros = s['prev'].get('openmeteo', [])
    validos, retroativos, futuros = [], [], []
    for reg in registros:
        coleta, prevista = reg.get('data_coleta'), reg.get('data_prevista')
        chuva_prev = reg.get('chuva_prevista_mm')
        if not coleta or not prevista or chuva_prev is None:
            continue
        lead = (d(prevista) - d(coleta)).days
        observado = s['ana'].get(prevista)
        item = {'data_coleta': coleta, 'data_prevista': prevista,
                'lead_dias': lead, 'chuva_prevista_mm': chuva_prev,
                'chuva_ana_mm': observado}
        if lead < 0:
            retroativos.append(item)  # dia já passado na coleta: análise
        elif observado is not None:
            validos.append((chuva_prev, observado))
        else:
            futuros.append(item)
    minimo = 30
    bloco = {
        'registros_openmeteo': len(registros),
        'pares_validos_previsao_x_ana': len(validos),
        'pares_retroativos_lead_negativo': retroativos,
        'previsoes_ainda_sem_observado': futuros,
        'minimo_para_metricas': minimo,
    }
    if len(validos) >= minimo:
        bloco['status'] = 'suficiente'
        bloco['metricas'] = metricas_pares(validos)
    else:
        bloco['status'] = 'insuficiente'
        bloco['leitura'] = (
            f"Só {len(validos)} par(es) previsão×observado com lead >= 0 "
            f"(mínimo declarado: {minimo}): nenhuma métrica de acerto da "
            'previsão é publicável ainda. Os registros com lead '
            'negativo são dias já passados na coleta (análise do '
            'modelo, valores iguais aos do ERA5) e não validam '
            'previsão. Conforme previsoes.json acumular coletas '
            'diárias, este bloco passa a calcular viés/MAE/RMSE/'
            'correlação automaticamente.')
    return bloco


# --------------------------------------------------------------------------
# 3) Defluência de montante × vazão do Paraíba
# --------------------------------------------------------------------------
def defluencia_x_vazao(s):
    # Santa Branca + Jaguari: a defluência de Paraibuna passa por
    # Santa Branca antes de chegar a Guaratinguetá; somar os três
    # contaria Paraibuna duas vezes. Mesma definição do snapshot
    # data/reservatorios.json (gerar_snapshots.py).
    montante = ('SANTA BRANCA', 'JAGUARI')
    defluencia, vertida = {}, {}
    for nome in montante:
        serie = s['ons']['series'][nome]
        i_def = serie['colunas'].index('vazao_defluente_m3s')
        i_ver = serie['colunas'].index('vazao_vertida_m3s')
        for linha in serie['dados']:
            if linha[i_def] is not None:
                defluencia[linha[0]] = defluencia.get(linha[0], 0.0) \
                    + linha[i_def]
            if linha[i_ver] is not None:
                vertida[linha[0]] = vertida.get(linha[0], 0.0) + linha[i_ver]
    vazao = {k: v for k, v in s['vazao'].items() if v is not None}
    # Pré-branqueamento: AR1 ajustado na defluência (x); o mesmo filtro
    # é aplicado às duas séries (Box–Jenkins) e os resíduos são
    # correlacionados por defasagem. Sem isso, a autocorrelação forte
    # das duas séries infla o r bruto em todas as defasagens.
    pares_ar1 = [(defluencia[iso(d(k) - timedelta(days=1))], v)
                 for k, v in sorted(defluencia.items())
                 if iso(d(k) - timedelta(days=1)) in defluencia]
    mx = media([p[0] for p in pares_ar1])
    my = media([p[1] for p in pares_ar1])
    phi = sum((x - mx) * (y - my) for x, y in pares_ar1) / \
        sum((x - mx) ** 2 for x, _ in pares_ar1)
    media_def = media(list(defluencia.values()))
    media_vaz = media(list(vazao.values()))

    def residuos(serie, media_serie):
        return {k: (v - media_serie)
                - phi * (serie[iso(d(k) - timedelta(days=1))]
                         - media_serie)
                for k, v in serie.items()
                if iso(d(k) - timedelta(days=1)) in serie}

    res_def = residuos(defluencia, media_def)
    res_vaz = residuos(vazao, media_vaz)
    tabela = []
    for lag in range(8):
        brutos = [(v, vazao[iso(d(k) + timedelta(days=lag))])
                  for k, v in sorted(defluencia.items())
                  if iso(d(k) + timedelta(days=lag)) in vazao]
        branqueados = [(v, res_vaz[iso(d(k) + timedelta(days=lag))])
                       for k, v in sorted(res_def.items())
                       if iso(d(k) + timedelta(days=lag)) in res_vaz]
        com_vert = [(v, vazao[iso(d(k) + timedelta(days=lag))])
                    for k, v in sorted(defluencia.items())
                    if iso(d(k) + timedelta(days=lag)) in vazao
                    and vertida.get(k, 0.0) > 0]
        sem_vert = [(v, vazao[iso(d(k) + timedelta(days=lag))])
                    for k, v in sorted(defluencia.items())
                    if iso(d(k) + timedelta(days=lag)) in vazao
                    and vertida.get(k, 0.0) == 0]
        rb, rp = pearson(brutos), pearson(branqueados)
        tabela.append({
            'defasagem_dias': lag,
            'bruta': {'r': r(rb), 'n': len(brutos),
                      'ic95_fisher': ic_fisher(rb, len(brutos))},
            'pre_branqueada_ar1': {'r': r(rp), 'n': len(branqueados),
                                   'ic95_fisher': ic_fisher(
                                       rp, len(branqueados))},
            'bruta_com_vertimento_montante': {
                'r': r(pearson(com_vert)), 'n': len(com_vert),
                'ic95_fisher': ic_fisher(pearson(com_vert),
                                         len(com_vert))},
            'bruta_sem_vertimento_montante': {
                'r': r(pearson(sem_vert)), 'n': len(sem_vert),
                'ic95_fisher': ic_fisher(pearson(sem_vert),
                                         len(sem_vert))},
        })
    melhor_bruta = max(tabela, key=lambda t: t['bruta']['r'] or -1)
    melhor_branq = max(tabela,
                       key=lambda t: t['pre_branqueada_ar1']['r'] or -1)
    publicado = s['snap_res'].get('correlacao_defluencia_vazao_'
                                  'guaratingueta', [])
    dif_pub = [abs(t['bruta']['r'] - p['r']) for t, p in
               zip(tabela, publicado)
               if t['bruta']['r'] is not None and p.get('r') is not None]
    dias_vert = sum(1 for k in defluencia if vertida.get(k, 0.0) > 0)
    return {
        'definicao': 'defluência de montante = soma diária de Santa '
                     'Branca + Jaguari (ONS, base diária '
                     'consistida; Paraibuna fora porque sua defluência passa '
                     'por Santa Branca); vazão = média diária ANA '
                     '58204000 '
                     '(Paraíba em Guaratinguetá); Funil é jusante e '
                     'fica fora',
        'periodo_pares': f"{min(vazao)} a {max(vazao)}",
        'phi_ar1_defluencia': r(phi),
        'dias_com_vertimento_montante': dias_vert,
        'dias_total_defluencia': len(defluencia),
        'por_defasagem': tabela,
        'defasagem_maior_r_bruta': melhor_bruta['defasagem_dias'],
        'defasagem_maior_r_pre_branqueada':
            melhor_branq['defasagem_dias'],
        'conferencia_snapshot_reservatorios': {
            'maior_diferenca_abs_r_bruta_vs_publicado':
                r(max(dif_pub), 4) if dif_pub else None,
            'nota': 'mesma definição do snapshot (Santa Branca + '
                    'Jaguari); diferença residual é arredondamento'},
        'leitura': (
            f"r bruto máximo {melhor_bruta['bruta']['r']} com "
            f"{melhor_bruta['defasagem_dias']} dia(s) de defasagem e r "
            f"pré-branqueado máximo "
            f"{melhor_branq['pre_branqueada_ar1']['r']} com "
            f"{melhor_branq['defasagem_dias']} dia(s): a defluência de "
            'montante compõe a vazão de base, mas a variação diária em '
            'Guaratinguetá é dominada pela bacia incremental (chuva '
            'local e afluentes). IC95 de Fisher do r bruto é otimista '
            '(ignora autocorrelação); o pré-branqueado é a leitura '
            'defensável da defasagem.'),
    }


# --------------------------------------------------------------------------
# 4) QC das séries de chuva
# --------------------------------------------------------------------------
def totais_mensais(serie):
    meses = defaultdict(lambda: [0.0, 0, 0.0, 0])
    for data_iso, v in serie.items():
        if v is None:
            continue
        m = meses[data_iso[:7]]
        m[0] += v
        m[1] += 1
        m[2] = max(m[2], v)
        m[3] += 1 if v == 0 else 0
    return {k: {'total_mm': r(v[0], 1), 'dias_com_leitura': v[1],
                'max_diario_mm': r(v[2], 1), 'dias_zero': v[3]}
            for k, v in sorted(meses.items())}


def referencia_mensal(estacao, mes, mensais):
    """Mediana dos totais das outras estações no mês (>=25 dias)."""
    outros = [m[mes]['total_mm'] for nome, m in mensais.items()
              if nome != estacao and mes in m
              and m[mes]['dias_com_leitura'] >= 25]
    return statistics.median(outros) if outros else None


def meses_sequencia(mes_ini, mes_fim):
    ano, mes = int(mes_ini[:4]), int(mes_ini[5:7])
    while f'{ano:04d}-{mes:02d}' <= mes_fim:
        yield f'{ano:04d}-{mes:02d}'
        mes += 1
        if mes > 12:
            ano, mes = ano + 1, 1


def qc(s):
    series = {'ANA 58204000': s['ana']}
    series.update(s['cem'])
    mensais = {nome: totais_mensais(serie)
               for nome, serie in series.items()}
    # Detector A: razão mensal contra a mediana das outras estações.
    mensais_era_qc = totais_mensais(s['era5'])
    sinalizados = []  # (estacao, mes, razao, detalhe)
    for nome, meses in mensais.items():
        for mes, m in meses.items():
            if m['dias_com_leitura'] < 25:
                continue
            ref = referencia_mensal(nome, mes, mensais)
            if ref is None or ref < 50:
                continue
            razao = m['total_mm'] / ref
            era_mes = mensais_era_qc.get(mes, {})
            confirma_super = era_mes.get('total_mm') and \
                m['total_mm'] > 2.0 * era_mes['total_mm']
            if razao < 0.5 or (razao > 2.0 and confirma_super):
                sinalizados.append({
                    'estacao': nome, 'mes': mes, 'total_mm': m['total_mm'],
                    'referencia_mediana_outras_mm': r(ref, 1),
                    'razao': r(razao, 2),
                    'dias_com_leitura': m['dias_com_leitura'],
                    'max_diario_mm': m['max_diario_mm'],
                    'dias_zero': m['dias_zero'],
                    'direcao': 'subregistro' if razao < 0.5
                    else 'superregistro'})
    # Agrupa meses consecutivos da mesma estação/direção em períodos.
    periodos = []
    for item in sorted(sinalizados, key=lambda x: (x['estacao'], x['mes'])):
        anterior = periodos[-1] if periodos else None
        if anterior and anterior['estacao'] == item['estacao'] \
                and anterior['direcao'] == item['direcao'] \
                and list(meses_sequencia(anterior['mes_fim'],
                                         item['mes']))[-2:-1] == \
                [anterior['mes_fim']] \
                and len(list(meses_sequencia(anterior['mes_fim'],
                                             item['mes']))) == 2:
            anterior['mes_fim'] = item['mes']
            anterior['meses'].append(item)
        else:
            periodos.append({'estacao': item['estacao'],
                             'direcao': item['direcao'],
                             'mes_inicio': item['mes'],
                             'mes_fim': item['mes'], 'meses': [item]})
    for p in periodos:
        p['total_estacao_mm'] = r(sum(m['total_mm'] for m in p['meses']), 1)
        p['total_referencia_mm'] = r(
            sum(m['referencia_mediana_outras_mm'] for m in p['meses']), 1)
        p['razao_periodo'] = r(p['total_estacao_mm']
                               / p['total_referencia_mm'], 2) \
            if p['total_referencia_mm'] else None
    # Detector B: sequência seca longa com referência chuvosa no período.
    sequencias = []
    for nome, serie in series.items():
        dias = sorted(serie)
        run = []
        for data_iso in dias + [None]:
            if data_iso is not None and serie[data_iso] == 0.0 and \
                    (not run or (d(data_iso) - d(run[-1])).days == 1):
                run.append(data_iso)
                continue
            if len(run) >= 20:
                ini, fim = d(run[0]), d(run[-1])
                refs = {}
                for outra, serie_outra in series.items():
                    if outra == nome:
                        continue
                    soma, conta = soma_janela(serie_outra, fim, len(run))
                    if conta >= 0.9 * len(run):
                        refs[outra] = r(soma, 1)
                soma_era, conta_era = soma_janela(s['era5'], fim, len(run))
                if conta_era >= 0.9 * len(run):
                    refs['ERA5 (modelo)'] = r(soma_era, 1)
                ref_max = max(refs.values()) if refs else None
                sequencias.append({
                    'estacao': nome, 'inicio': run[0], 'fim': run[-1],
                    'dias_zero_consecutivos': len(run),
                    'referencias_no_periodo_mm': refs,
                    'suspeita': bool(ref_max is not None and ref_max >= 75),
                    'criterio': '>=20 dias zero e alguma referência '
                                '>=75 mm no mesmo período'})
            run = [data_iso] if data_iso is not None \
                and serie[data_iso] == 0.0 else []
    # Detector C: lacunas (ausente ou null) >=15 dias dentro da série.
    lacunas = []
    for nome, serie in series.items():
        dias = sorted(serie)
        dia, fim = d(dias[0]), d(dias[-1])
        run = []
        while dia <= fim:
            v = serie.get(iso(dia))
            if v is None:
                run.append(iso(dia))
            else:
                if len(run) >= 15:
                    lacunas.append({'estacao': nome, 'inicio': run[0],
                                    'fim': run[-1], 'dias': len(run)})
                run = []
            dia += timedelta(days=1)
        if len(run) >= 15:
            lacunas.append({'estacao': nome, 'inicio': run[0],
                            'fim': run[-1], 'dias': len(run)})
    # Auditoria dos nomeados: antes (3 meses) / durante / depois (3).
    mensais_era = totais_mensais(s['era5'])
    nomeados = []
    for estacao, mes_ini, mes_fim, rotulo in NOMEADOS_QC:
        meses = list(meses_sequencia(mes_ini, mes_fim))
        antes = list(meses_sequencia(
            iso(d(mes_ini + '-01') - timedelta(days=92))[:7],
            iso(d(mes_ini + '-01') - timedelta(days=1))[:7]))[-3:]
        depois_ini = iso(d(mes_fim + '-28') + timedelta(days=4))[:7]
        ultimo_mes = max(mensais_era) if mensais_era else depois_ini
        depois = [m for m in meses_sequencia(
            depois_ini,
            iso(d(depois_ini + '-01') + timedelta(days=92))[:7])
            if m <= ultimo_mes][:3]

        def bloco(lista_meses):
            linhas = []
            for mes in lista_meses:
                m = mensais[estacao].get(mes)
                ref = referencia_mensal(estacao, mes, mensais)
                linhas.append({
                    'mes': mes,
                    'total_mm': m['total_mm'] if m else None,
                    'dias_com_leitura': m['dias_com_leitura'] if m else 0,
                    'max_diario_mm': m['max_diario_mm'] if m else None,
                    'referencia_mediana_outras_mm': r(ref, 1),
                    'razao': r(m['total_mm'] / ref, 2)
                    if m and ref else None,
                    'era5_mm': mensais_era.get(mes, {}).get('total_mm'),
                    'razao_vs_era5': r(
                        m['total_mm']
                        / mensais_era[mes]['total_mm'], 2)
                    if m and mensais_era.get(mes, {}).get('total_mm')
                    else None})
            return linhas

        durante = bloco(meses)
        razoes = [x['razao'] for x in durante if x['razao'] is not None]
        razoes_era = [x['razao_vs_era5'] for x in durante
                      if x['razao_vs_era5'] is not None
                      and (x['era5_mm'] or 0) >= 50]
        confirmado = (razoes and min(razoes) < 0.5) or \
            (razoes_era and min(razoes_era) < 0.1)
        nomeados.append({
            'rotulo': rotulo, 'estacao': estacao,
            'periodo': f'{mes_ini} a {mes_fim}',
            'antes_3_meses': bloco(antes), 'durante': durante,
            'depois_3_meses': bloco(depois),
            'meses_com_razao_abaixo_de_0_5': sum(
                1 for x in razoes if x < 0.5),
            'veredito': 'subregistro confirmado pela razão contra as '
                        'outras estações/ERA5' if confirmado else
                        'sem evidência de subregistro pela razão mensal '
                        '(ver sequência seca/lacuna)'})
    return {'series': series, 'mensais': mensais, 'periodos': periodos,
            'sinalizados': sinalizados, 'sequencias': sequencias,
            'lacunas': lacunas, 'nomeados': nomeados}


def impactos_qc(s, bloco_qc, era5_bloco):
    ana = s['ana']
    # Sequência seca ANA: com e sem o período suspeito (vira lacuna).
    def maior_sequencia(excluir=None):
        melhor, run = (0, None, None), []
        for data_iso in sorted(ana):
            dentro = excluir and excluir[0] <= data_iso <= excluir[1]
            if ana[data_iso] == 0.0 and not dentro and \
                    (not run or (d(data_iso) - d(run[-1])).days == 1):
                run.append(data_iso)
            else:
                if len(run) > melhor[0]:
                    melhor = (len(run), run[0], run[-1])
                run = [data_iso] if ana[data_iso] == 0.0 \
                    and not dentro else []
        if len(run) > melhor[0]:
            melhor = (len(run), run[0], run[-1])
        return {'dias': melhor[0], 'inicio': melhor[1], 'fim': melhor[2]}

    # Climatologia out–nov ANA com/sem 2019.
    def total_ano_meses(ano, meses):
        vals = [(k, v) for k, v in ana.items()
                if k.startswith(str(ano)) and k[5:7] in meses
                and v is not None]
        return r(sum(v for _, v in vals), 1), len(vals)

    out_nov = {str(ano): {'total_mm': total_ano_meses(ano, ('10', '11'))[0],
                          'dias_com_leitura':
                          total_ano_meses(ano, ('10', '11'))[1]}
               for ano in range(2019, 2027)}
    com = [v['total_mm'] for v in out_nov.values()]
    sem = [v['total_mm'] for ano, v in out_nov.items() if ano != '2019']
    normais = {n['mes']: n['precipitacao_mm'] for n in s['normais']}
    anual_2019, dias_2019 = total_ano_meses(
        2019, tuple(f'{m:02d}' for m in range(1, 13)))
    soma_era_susp, _ = soma_janela(s['era5'], d(ANA_SUSPEITO[1]),
                                   (d(ANA_SUSPEITO[1])
                                    - d(ANA_SUSPEITO[0])).days + 1)
    return {
        'sequencia_seca_ana': {
            'publicada_snapshot_chuva': s['snap_chuva'].get(
                'sequencia_seca'),
            'recalculada_com_periodo_suspeito': maior_sequencia(),
            'recalculada_sem_periodo_suspeito': maior_sequencia(
                ANA_SUSPEITO),
            'leitura': 'A maior sequência seca publicada (81 dias, '
                       'set–nov/2019) é o próprio período suspeito: '
                       'tratando-o como sem leitura, a maior sequência '
                       'real cai para a segunda colocada. Não publicar '
                       'os 81 dias como recorde climático sem a '
                       'ressalva de subregistro.'},
        'climatologia_out_nov_ana': {
            'por_ano': out_nov,
            'media_com_2019_mm': r(media(com), 1),
            'mediana_com_2019_mm': r(statistics.median(com), 1),
            'media_sem_2019_mm': r(media(sem), 1),
            'mediana_sem_2019_mm': r(statistics.median(sem), 1),
            'normal_modelo_out_mais_nov_mm': r(
                (normais.get(10) or 0) + (normais.get(11) or 0), 1),
            'ressalva': '2021 tem novembro parcial (lacuna ANA desde '
                        '21/11/2021) e entra subestimado nas duas '
                        'contas; normais são modelo Climate-Data.org '
                        '1991–2021, referência declarada'},
        'acumulado_2019_ana': {
            'total_observado_mm': anual_2019,
            'dias_com_leitura': dias_2019,
            'era5_no_periodo_suspeito_mm': r(soma_era_susp, 1),
            'leitura': 'O total de 2019 carrega ~81 dias de zero '
                       'suspeito no início da estação chuvosa; o ERA5 '
                       'no mesmo período indica a ordem de grandeza '
                       'que falta, mas NÃO é correção: o total oficial '
                       'segue o observado, com ressalva.'},
        'era5_x_ana_antes_depois': {
            'com_periodo_suspeito': era5_bloco['diario'],
            'sem_periodo_suspeito':
                era5_bloco['diario_sem_ana_suspeito_set_nov_2019']},
    }


# --------------------------------------------------------------------------
def main():
    s = carregar_series()
    bloco_qc = qc(s)
    cem_excluidos = {(x['estacao'], x['mes'])
                     for x in bloco_qc['sinalizados']
                     if x['direcao'] == 'subregistro'
                     and x['estacao'] != 'ANA 58204000'}
    hind = hindcast(s, cem_excluidos)
    era5_bloco = era5_x_ana(s)
    openmeteo = openmeteo_x_ana(s)
    deflu = defluencia_x_vazao(s)
    impactos = impactos_qc(s, bloco_qc, era5_bloco)
    matriz = hind['matriz_confusao_nivel_maior_igual_2']
    cores = hind['alagamento_pct_por_cor']
    pct_laranja_mais = r(cores['laranja']['pct'] + cores['vermelho']['pct'],
                         2)
    saida = {
        'meta': {
            'fonte': 'Validação calculada por scripts/validacao.py sobre '
                     'o histórico canônico versionado',
            'versao_ferramenta': VERSAO,
            'gerado_em': AGORA,
            'arquivos_lidos': [
                'data/historico/chuva-ana.json',
                'data/historico/cemaden.json',
                'data/historico/era5.json',
                'data/historico/referencias.json',
                'data/historico/previsoes.json',
                'data/historico/rios-ana.json',
                'data/historico/reservatorios-ons.json',
                'data/chuva.json', 'data/cemaden.json',
                'data/reservatorios.json'],
            'conferencia_snapshots': {
                'chuva_periodo': s['snap_chuva']['meta'].get('periodo'),
                'chuva_versao': s['snap_chuva']['meta'].get(
                    'versao_ferramenta'),
                'cemaden_cobertura': s['snap_cem']['meta'].get(
                    'cobertura'),
                'reservatorios_periodo': s['snap_res']['meta'].get(
                    'periodo')},
            'metodo': [
                'Hindcast: para cada dia D de 2019–2026, chuva48 = ANA '
                'observada de D + D+1 como proxy declarada da previsão '
                'de 48 h; solo30/solo15 e CEMADEN72 antecedentes '
                'estritos (terminam em D-1); cobertura mínima solo '
                '27/30 e 13/15 dias; CEMADEN72 = maior estação com '
                '3/3 dias. Evento observado se cai na janela [D, D+1].',
                'ERA5×ANA: pares diários com os dois valores; mensal '
                'com >=25 dias pareados e somas nos mesmos dias. '
                'Open-Meteo×ANA: só pares com lead >=0 e observado '
                'existente; métricas só com n>=30.',
                'Defluência×vazão: Santa Branca + Jaguari (ONS; Paraibuna '
                'passa por Santa Branca) × vazão média '
                'ANA, defasagens 0–7; pré-branqueamento AR1 ajustado '
                'na defluência e aplicado às duas séries; estratos por '
                'vertimento de montante no dia da defluência.',
                'QC: razão do total mensal contra a mediana das outras '
                'estações (mês >=25 dias, referência >=50 mm; sinaliza '
                '<0,5 ou >2,0), sequência >=20 dias zero com referência '
                '>=75 mm no período, lacuna >=15 dias. Período '
                'sinalizado é suspeito, nunca corrigido por chute.',
            ],
            'limitacoes': [
                'Proxy perfeita: a chuva48 do hindcast é a observada; '
                'POD real com previsão Open-Meteo será menor. O '
                'hindcast valida os limiares, não a previsão.',
                'Registro de eventos incompleto e enviesado para '
                'desastres grandes: 12 dos 13 Atlas são anteriores à '
                'série ANA (2006–2013) e só 4 eventos datados caem em '
                '2019–2026. FAR/CSI são tetos pessimistas; POD tem IC '
                'largo. Ausência de registro não é ausência de '
                'alagamento.',
                'Tamandaré fev/2024 não tem dia exato e pode ser o '
                'mesmo episódio do Atlas de 22/02/2024: entra como '
                'leitura do mês, fora da matriz.',
                'Intensidade horária e piso de aviso INMET do app não '
                'entram no hindcast (sem série diária equivalente).',
                'CEMADEN diário só existe de dez/2019 (São Benedito de '
                'nov/2020) a nov/2026: em 2019 o bônus CEMADEN nunca '
                'dispara e em dez/2026 idem.',
                'Séries com subregistro sinalizado no QC (ANA '
                'set–nov/2019; estações CEMADEN em vários meses) '
                'contaminam solo, CEMADEN72 e climatologia; variantes '
                'sem os suspeitos acompanham cada bloco.',
                'ERA5 é reanálise em grade, não estação pontual: parte '
                'do erro diário é representatividade espacial.',
                'Correlação defluência×vazão é associação, não '
                'causalidade operacional; IC de Fisher ignora '
                'autocorrelação (ver pré-branqueada).',
            ],
        },
        'hindcast_semaforo': hind,
        'era5_x_ana': era5_bloco,
        'openmeteo_x_ana': openmeteo,
        'defluencia_x_vazao': deflu,
        'qc': {
            'criterios': {
                'razao_mensal': 'total do mês / mediana das outras '
                                'estações; sinaliza <0,5 (subregistro) '
                                'ou >2,0 com confirmação >2x ERA5 '
                                '(superregistro), mês com >=25 '
                                'dias e referência >=50 mm',
                'sequencia_seca': '>=20 dias zero consecutivos com '
                                  'alguma referência (outra estação ou '
                                  'ERA5) >=75 mm no período',
                'lacuna': '>=15 dias ausentes/null dentro do período '
                          'da série'},
            'periodos_suspeitos_razao_mensal': bloco_qc['periodos'],
            'sequencias_secas_longas': bloco_qc['sequencias'],
            'lacunas': bloco_qc['lacunas'],
            'auditoria_nomeados': bloco_qc['nomeados'],
            'impactos_antes_depois': impactos,
        },
        'conclusoes': [
            f"Semáforo laranja+ em {pct_laranja_mais}% dos "
            f"{hind['dias_avaliaveis']} dias avaliáveis (2019–2026, "
            'proxy observada); POD='
            f"{matriz['pod_probabilidade_deteccao']} (IC95 Wilson "
            f"{matriz['pod_ic95_wilson']}) e FAR="
            f"{matriz['far_razao_falso_alarme']} contra apenas 4 "
            'eventos datados registrados — limiares não são refutados '
            'nem calibrados por esse n; a frequência de alerta é o '
            'número acionável.',
            'ERA5×ANA diário: viés '
            f"{era5_bloco['diario']['vies_modelo_menos_observado']} "
            f"mm/dia, MAE {era5_bloco['diario']['mae']} mm, r="
            f"{era5_bloco['diario']['correlacao_pearson']} "
            f"(n={era5_bloco['diario']['n']}); mensal r="
            f"{era5_bloco['mensal']['correlacao_pearson']} "
            f"(n={era5_bloco['mensal']['n']} meses).",
            f"Open-Meteo×ANA: {openmeteo['status']} "
            f"({openmeteo['pares_validos_previsao_x_ana']} pares "
            'válidos) — ainda não há como medir o acerto da previsão '
            'que alimenta o semáforo.',
            'Defluência×vazão: r bruto máximo '
            f"{max(t['bruta']['r'] for t in deflu['por_defasagem'])} "
            f"({deflu['defasagem_maior_r_bruta']}d), pré-branqueado "
            'máximo '
            f"{max(t['pre_branqueada_ar1']['r'] for t in deflu['por_defasagem'])} "
            f"({deflu['defasagem_maior_r_pre_branqueada']}d) — montante "
            'é base, não gatilho diário.',
            f"QC: {len(bloco_qc['periodos'])} período(s) suspeito(s) "
            'por razão mensal, '
            f"{sum(1 for x in bloco_qc['sequencias'] if x['suspeita'])} "
            'sequência(s) seca(s) suspeita(s) e '
            f"{len(bloco_qc['lacunas'])} lacuna(s) >=15 dias; a maior "
            'sequência seca publicada é o subregistro ANA de '
            'set–nov/2019, não um recorde climático.',
        ],
    }
    destino = os.path.join(DATA, 'validacao.json')
    with open(destino, 'w', encoding='utf-8') as f:
        json.dump(saida, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'data/validacao.json gerado ({os.path.getsize(destino)} bytes)')
    for linha in saida['conclusoes']:
        print(' -', linha)


if __name__ == '__main__':
    main()
