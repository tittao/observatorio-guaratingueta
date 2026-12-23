#!/usr/bin/env python3
"""Gera snapshots JSON ricos do Observatório a partir do banco de clima local.

Uso: python3 scripts/gerar_snapshots.py [--db caminho] [--saida data]
Requer apenas a biblioteca padrão para os snapshots tabulares. A conversão de
shapefiles (FBDS e suscetibilidade IPT/CPRM) usa pyshp+pyproj+shapely se
estiverem instalados; sem eles, mantém os GeoJSON já existentes.
Regras: campo vazio é sem leitura (NULL), nunca zero; chuva oficial ANA/CEMADEN;
ERA5/Open-Meteo é modelo e vai rotulado como tal.
"""
import argparse, json, math, os, sqlite3, statistics, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PADRAO = os.path.expanduser('~/workspace/user/clima/alertas/alertas.db')
AGORA = datetime.now(timezone(timedelta(hours=-3))).isoformat(timespec='seconds')

def meta(fonte, periodo, cobertura, ressalvas):
    return {'fonte': fonte, 'periodo': periodo, 'cobertura': cobertura,
            'ressalvas': ressalvas, 'gerado_em': AGORA}

def gravar(saida, nome, obj):
    caminho = os.path.join(saida, nome)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    print(nome, os.path.getsize(caminho))

def pct(valores, p):
    v = sorted(x for x in valores if x is not None)
    if not v: return None
    k = (len(v) - 1) * p / 100
    lo, hi = math.floor(k), math.ceil(k)
    return round(v[lo] if lo == hi else v[lo] * (hi - k) + v[hi] * (k - lo), 2)

def percentil_de(valor, valores):
    v = [x for x in valores if x is not None]
    if valor is None or not v: return None
    return round(100 * sum(1 for x in v if x <= valor) / len(v), 1)

def resumo(valores):
    v = [x for x in valores if x is not None]
    if not v: return {'n': 0}
    return {'n': len(v), 'min': round(min(v), 2), 'p10': pct(v, 10), 'p25': pct(v, 25),
            'mediana': pct(v, 50), 'media': round(statistics.mean(v), 2),
            'p75': pct(v, 75), 'p90': pct(v, 90), 'p95': pct(v, 95), 'p99': pct(v, 99),
            'max': round(max(v), 2)}

def d(s): return date.fromisoformat(str(s)[:10])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', default=DB_PADRAO)
    ap.add_argument('--saida', default=os.path.join(RAIZ, 'data'))
    a = ap.parse_args()
    c = sqlite3.connect(a.db); c.row_factory = sqlite3.Row
    q = lambda sql, *p: [dict(r) for r in c.execute(sql, p)]

    # ---------- CHUVA ANA ----------
    chuva = q('SELECT data, precipitacao_mm mm, leituras_15min leituras FROM chuva_diaria ORDER BY data')
    normais = q('SELECT * FROM normais_climate_data ORDER BY mes')
    normal_mes = {r['mes']: r['precipitacao_mm'] for r in normais}
    por_ano, por_mes = defaultdict(list), defaultdict(list)
    for r in chuva:
        dt = d(r['data']); por_ano[dt.year].append(r); por_mes[(dt.year, dt.month)].append(r)
    anos = []
    for ano in sorted(por_ano):
        rs = por_ano[ano]; validos = [r for r in rs if r['mm'] is not None]
        anos.append({'ano': ano, 'total_mm': round(sum(r['mm'] for r in validos), 1),
                     'dias_com_leitura': len(validos), 'dias_sem_leitura': len(rs) - len(validos),
                     'dias_chuva': sum(1 for r in validos if r['mm'] >= 0.2),
                     'dias_10mm': sum(1 for r in validos if r['mm'] >= 10),
                     'dias_25mm': sum(1 for r in validos if r['mm'] >= 25),
                     'dias_50mm': sum(1 for r in validos if r['mm'] >= 50),
                     'maior_dia_mm': max((r['mm'] for r in validos), default=None),
                     'completo': len(validos) >= 360})
    meses = []
    for (ano, mes) in sorted(por_mes):
        rs = por_mes[(ano, mes)]; validos = [r for r in rs if r['mm'] is not None]
        total = round(sum(r['mm'] for r in validos), 1)
        meses.append({'ano': ano, 'mes': mes, 'total_mm': total, 'normal_mm': normal_mes[mes],
                      'pct_normal': round(100 * total / normal_mes[mes], 1) if normal_mes[mes] else None,
                      'dias_com_leitura': len(validos), 'dias_no_mes': len(rs),
                      'dias_chuva': sum(1 for r in validos if r['mm'] >= 0.2),
                      'maior_dia_mm': max((r['mm'] for r in validos), default=None)})
    # sequências e janelas móveis (só dias consecutivos com leitura)
    def sequencias(pred):
        melhor = atual = 0; ini = fim = ini_atual = None; anterior = None
        for r in chuva:
            dt = d(r['data'])
            ok = r['mm'] is not None and pred(r['mm']) and (anterior is None or (dt - anterior).days == 1)
            if ok:
                if atual == 0: ini_atual = dt
                atual += 1
                if atual > melhor: melhor, ini, fim = atual, ini_atual, dt
            else:
                atual = 1 if (r['mm'] is not None and pred(r['mm'])) else 0
                ini_atual = dt if atual else None
                if atual > melhor: melhor, ini, fim = atual, ini_atual, dt
            anterior = dt
        return {'dias': melhor, 'inicio': str(ini), 'fim': str(fim)}
    janelas = {}
    for tam in (3, 7, 15, 30, 60, 90):
        melhor = None
        for i in range(len(chuva) - tam + 1):
            trecho = chuva[i:i + tam]
            if any(r['mm'] is None for r in trecho): continue
            if (d(trecho[-1]['data']) - d(trecho[0]['data'])).days != tam - 1: continue
            soma = sum(r['mm'] for r in trecho)
            if melhor is None or soma > melhor['total_mm']:
                melhor = {'total_mm': round(soma, 1), 'inicio': trecho[0]['data'], 'fim': trecho[-1]['data']}
        janelas[f'{tam}d'] = melhor
    ult = chuva[-1]; ult_dt = d(ult['data'])
    def acumulado(dias, ate=ult_dt):
        rs = [r for r in chuva if ate - timedelta(days=dias - 1) <= d(r['data']) <= ate]
        v = [r for r in rs if r['mm'] is not None]
        return {'total_mm': round(sum(r['mm'] for r in v), 1), 'dias_com_leitura': len(v), 'dias': dias}
    mes_atual = [m for m in meses if m['ano'] == ult_dt.year and m['mes'] == ult_dt.month][0]
    ano_atual = [x for x in anos if x['ano'] == ult_dt.year][0]
    # acumulado do ano até a mesma data, anos anteriores
    def acum_ate(ano, mes, dia):
        rs = [r for r in chuva if d(r['data']).year == ano and d(r['data']) <= date(ano, mes, dia) and r['mm'] is not None]
        return round(sum(r['mm'] for r in rs), 1), len(rs)
    comparativo_ano = [{'ano': ano, 'acumulado_mm': acum_ate(ano, ult_dt.month, ult_dt.day)[0],
                        'dias_com_leitura': acum_ate(ano, ult_dt.month, ult_dt.day)[1]}
                       for ano in sorted(por_ano)]
    extremos = sorted([r for r in chuva if r['mm'] is not None], key=lambda r: -r['mm'])[:30]
    # climatologia mensal da própria série (anos com leitura no mês)
    clim_mes = []
    for mes in range(1, 13):
        totais = [m['total_mm'] for m in meses if m['mes'] == mes and m['dias_com_leitura'] >= 25]
        clim_mes.append({'mes': mes, 'normal_modelo_mm': normal_mes[mes], 'serie': resumo(totais)})
    gravar(a.saida, 'chuva.json', {
        'meta': meta('ANA, estação telemétrica 58204000 (Paraíba do Sul em Guaratinguetá); normais Climate-Data.org 1991–2021 (modelo)',
                     f"{chuva[0]['data']} a {ult['data']}", f"{sum(1 for r in chuva if r['mm'] is not None)} dias com leitura de {len(chuva)}",
                     'Dia sem leitura é NULL, nunca zero. 2021 e 2022 têm falhas longas e não são comparáveis como ano completo. Normal é referência modelada, não medição.'),
        'atual': {'data': ult['data'], 'ultimo_dia_mm': ult['mm'],
                  'acumulados': {f'{n}d': acumulado(n) for n in (1, 3, 7, 15, 30, 60, 90)},
                  'mes': mes_atual, 'ano': ano_atual,
                  'pct_normal_anual': round(100 * ano_atual['total_mm'] / sum(normal_mes.values()), 1)},
        'anos': anos, 'meses': meses, 'comparativo_ano_ate_data': comparativo_ano,
        'climatologia_mensal': clim_mes, 'normais': normais,
        'extremos_diarios': extremos, 'janelas_recordes': janelas,
        'sequencia_chuvosa': sequencias(lambda mm: mm >= 0.2),
        'sequencia_seca': sequencias(lambda mm: mm < 0.2),
        'distribuicao_diaria': resumo([r['mm'] for r in chuva if r['mm'] and r['mm'] >= 0.2]),
        'serie_diaria': [[r['data'], r['mm']] for r in chuva]})

    # ---------- CEMADEN ----------
    cem = q('SELECT cod_estacao, nome_estacao, data_local, chuva_mm, leituras FROM cemaden_chuva_diaria ORDER BY data_local')
    estacoes = {}
    for r in cem:
        e = estacoes.setdefault(r['nome_estacao'], {'cod': r['cod_estacao'], 'anos': defaultdict(list), 'serie': []})
        e['anos'][int(r['data_local'][:4])].append(r); e['serie'].append([r['data_local'], r['chuva_mm'], r['leituras']])
    cem_out = {}
    for nome, e in estacoes.items():
        cem_out[nome] = {'cod': e['cod'], 'serie_diaria': e['serie'],
                         'anos': [{'ano': ano, 'total_mm': round(sum(x['chuva_mm'] or 0 for x in rs), 1),
                                   'dias': len(rs), 'leituras': sum(x['leituras'] or 0 for x in rs),
                                   'maior_dia_mm': max((x['chuva_mm'] or 0 for x in rs), default=None)}
                                  for ano, rs in sorted(e['anos'].items())]}
    coords = {r['nome_estacao']: [r['latitude'], r['longitude']] for r in
              q('SELECT nome_estacao, latitude, longitude FROM cemaden_chuva_horaria GROUP BY nome_estacao')}
    atuais = q('SELECT * FROM pluviometros_cemaden WHERE coletado_em=(SELECT max(coletado_em) FROM pluviometros_cemaden)')
    gravar(a.saida, 'cemaden.json', {
        'meta': meta('CEMADEN, pluviômetros automáticos de Guaratinguetá (retroativo jan/2020–nov/2026 + acumulados correntes)',
                     '2020-01 a 2026-12', f"{len(cem)} dias-estação",
                     'Cobertura varia por estação e ano; soma anual só comparável junto com a contagem de leituras. Horários correntes em UTC na fonte.'),
        'estacoes': cem_out, 'coordenadas': coords, 'acumulados_atuais': atuais})

    # ---------- RIOS ----------
    def serie_rio(tabela, nome, fonte, ressalva):
        rs = q(f'SELECT * FROM {tabela} ORDER BY data')
        niveis = [r['nivel_medio'] for r in rs]; vazoes = [r['vazao_media'] for r in rs]
        ult_r = rs[-1]
        # percentil do valor atual dentro do mesmo mês do ano (sazonal) e geral
        mesmo_mes = [r['vazao_media'] for r in rs if int(r['data'][5:7]) == int(ult_r['data'][5:7])]
        return {'nome': nome, 'meta': meta(fonte, f"{rs[0]['data']} a {ult_r['data']}", f"{len(rs)} dias", ressalva),
                'atual': ult_r,
                'nivel_cm': resumo(niveis), 'vazao_m3s': resumo(vazoes),
                'vazao_percentil_geral': percentil_de(ult_r['vazao_media'], vazoes),
                'vazao_percentil_mes': percentil_de(ult_r['vazao_media'], mesmo_mes),
                'nivel_percentil_geral': percentil_de(ult_r['nivel_medio'], niveis),
                'maiores_vazoes': sorted(rs, key=lambda r: -(r['vazao_media'] or 0))[:15],
                'serie': [[r['data'], round(r['nivel_medio'], 1) if r['nivel_medio'] is not None else None,
                           round(r['vazao_media'], 1) if r['vazao_media'] is not None else None] for r in rs]}
    paraiba = serie_rio('rio_paraiba_ana', 'Rio Paraíba do Sul — ANA 58204000',
                        'ANA, estação telemétrica 58204000', 'Nível em cm na régua da estação; vazão da curva-chave da ANA.')
    piagui = serie_rio('rio_piagui_ana', 'Rio Piagui — ANA 58212150 (PCH Lavrinhas)',
                       'ANA, estação telemétrica 58212150', 'Série desde 2024; conferir buracos antes de comparar anos.')
    sibh = {}
    for pref, nome, extra in [('2D-067', 'Barragem dos Mottas (Aparecida)', 'Cota em m; extravasamento em 582,14 m (API SIBH). Telemetria desde mai/2025.'),
                              ('2D-006', 'Rio Paraíba do Sul — Rio Comprido', 'Nível em cm na régua do posto; segunda régua independente do Paraíba.'),
                              ('D2-088', 'Pluviômetro Rio Comprido', 'Chuva diária do posto; série esparsa, 2025 incompleto.')]:
        rs = q('SELECT data, valor, valor_max, valor_min, leituras FROM sibh_medicoes_diarias WHERE prefixo=? ORDER BY data', pref)
        if not rs: continue
        fator = 0.01 if pref == '2D-067' else 1
        sibh[pref] = {'nome': nome, 'meta': meta('SP Águas (ex-DAEE), SIBH', f"{rs[0]['data']} a {rs[-1]['data']}",
                                                 f"{len(rs)} dias", extra),
                      'atual': {**rs[-1], 'valor_convertido': round(rs[-1]['valor'] * fator, 2),
                                'max_convertido': round(rs[-1]['valor_max'] * fator, 2)},
                      'resumo': resumo([r['valor'] * fator for r in rs]),
                      'percentil_atual': percentil_de(rs[-1]['valor'], [r['valor'] for r in rs]),
                      'serie': [[r['data'], round(r['valor'] * fator, 2), round(r['valor_max'] * fator, 2)] for r in rs]}
    if '2D-067' in sibh:
        sibh['2D-067']['cota_extravasamento_m'] = 582.14
        sibh['2D-067']['distancia_extravasamento_m'] = round(582.14 - sibh['2D-067']['atual']['max_convertido'], 2)
    gravar(a.saida, 'rios.json', {'paraiba': paraiba, 'piagui': piagui, 'sibh': sibh})

    # ---------- RESERVATÓRIOS ONS ----------
    nomes = ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL']
    rotulo = {'PARAIBUNA': 'Paraibuna', 'SANTA BRANCA': 'Santa Branca', 'JAGUARI': 'Jaguari', 'FUNIL': 'Funil (jusante)'}
    reserv = {}
    for nome in nomes:
        rs = q('SELECT data, nivel_montante, volume_util_pct, vazao_afluente, vazao_defluente, vazao_turbinada, vazao_vertida '
               'FROM reservatorios_ons_diario WHERE nome=? ORDER BY data', nome)
        ult_r = rs[-1]
        mesmo_dia = [r['volume_util_pct'] for r in rs if r['data'][5:] == ult_r['data'][5:] and r['data'] < ult_r['data']]
        reserv[nome] = {'nome': rotulo[nome], 'montante_de_guaratingueta': nome != 'FUNIL',
                        'atual': ult_r, 'volume_resumo': resumo([r['volume_util_pct'] for r in rs]),
                        'volume_mesmo_dia_anos_anteriores': resumo(mesmo_dia),
                        'defluencia_resumo': resumo([r['vazao_defluente'] for r in rs]),
                        'serie_diaria_2024_hoje': [[r['data'], r['volume_util_pct'], r['vazao_defluente'], r['vazao_vertida']]
                                                   for r in rs if r['data'] >= '2024-01-01'],
                        'serie_mensal': None}
        mensal = defaultdict(list)
        for r in rs: mensal[r['data'][:7]].append(r['volume_util_pct'])
        reserv[nome]['serie_mensal'] = [[m, round(statistics.mean([x for x in v if x is not None]), 1)]
                                       for m, v in sorted(mensal.items()) if any(x is not None for x in v)]
    # correlação defluência (Santa Branca+Jaguari) × vazão em Guaratinguetá, defasagens 0-7
    defl = defaultdict(float)
    for r in q("SELECT data, vazao_defluente FROM reservatorios_ons_diario WHERE nome IN ('SANTA BRANCA','JAGUARI')"):
        if r['vazao_defluente'] is not None: defl[r['data']] += r['vazao_defluente']
    vaz = {r['data']: r['vazao_media'] for r in q('SELECT data, vazao_media FROM rio_paraiba_ana')}
    correl = []
    for lag in range(0, 8):
        pares = [(v, vaz[str(d(k) + timedelta(days=lag))]) for k, v in defl.items()
                 if str(d(k) + timedelta(days=lag)) in vaz and vaz[str(d(k) + timedelta(days=lag))] is not None]
        if len(pares) > 30:
            xs = [p[0] for p in pares]; ys = [p[1] for p in pares]
            mx, my = statistics.mean(xs), statistics.mean(ys)
            num = sum((x - mx) * (y - my) for x, y in pares)
            den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
            correl.append({'defasagem_dias': lag, 'r': round(num / den, 3) if den else None, 'n': len(pares)})
    gravar(a.saida, 'reservatorios.json', {
        'meta': meta('ONS, dados abertos (base diária consistida, publicada com um dia de atraso)',
                     '2015-01-01 a ' + reserv['PARAIBUNA']['atual']['data'], '4 reservatórios do eixo principal',
                     'Montante de Guaratinguetá: Paraibuna, Santa Branca e Jaguari. Funil é jusante; a liberação dele não chega à cidade. '
                     'Na base horária as vazões de Santa Branca vêm zeradas desde mai/2026; aqui usa-se a base diária.'),
        'reservatorios': reserv, 'correlacao_defluencia_vazao_guaratingueta': correl,
        'leitura': 'Correlação máxima com defasagem de 3–4 dias e fraca: a vazão em Guaratinguetá é dominada pela bacia incremental '
                   '(chuva local e afluentes Piagui, Guaratinguetá, Mottas). A defluência de montante compõe a vazão de base; '
                   'mudança de patamar de operação, como vertimento grande, chega amortecida em 3–4 dias.'})

    # ---------- ALERTAS E DESASTRES ----------
    inmet = q('SELECT codigo, descricao, severidade, cor, inicio, fim, riscos, instrucoes, emitido_em FROM alertas_inmet ORDER BY inicio')
    agora = datetime.now(timezone(timedelta(hours=-3))).replace(tzinfo=None)
    def parse_dt(s):
        try: return datetime.fromisoformat(str(s).replace('Z', ''))
        except Exception: return None
    vigentes = [r for r in inmet if parse_dt(r['inicio']) and parse_dt(r['fim']) and parse_dt(r['inicio']) <= agora <= parse_dt(r['fim'])]
    celular = q('SELECT data_hora, tipo, texto FROM alertas_celular ORDER BY data_hora')
    atlas = q('SELECT protocolo, data_evento, cod_cobrade, tipo_desastre, obitos, desabrigados, desalojados, '
              'danos_materiais FROM desastres_atlas')
    for r in atlas:
        dd, mm, aa = r['data_evento'].split('/'); r['data_iso'] = f'{aa}-{mm}-{dd}'
        # danos_materiais veio multiplicado por 100 na importação; corrigir pela ordem de grandeza do dados_json
        if r['danos_materiais'] and r['danos_materiais'] > 1e8: r['danos_materiais'] = round(r['danos_materiais'] / 100, 2)
    atlas.sort(key=lambda r: r['data_iso'])
    gravar(a.saida, 'alertas.json', {
        'meta': meta('INMET (avisos que abrangem o geocode 3518404), Defesa Civil (SMS 40199 no aparelho), '
                     'CEMADEN (alertas ativos), Atlas Digital de Desastres Sedec/MIDR (S2iD)',
                     'INMET abr–dez/2026; SMS out–dez/2026; Atlas 2006–2024',
                     f"{len(inmet)} avisos INMET, {len(celular)} SMS, {len(atlas)} registros Atlas",
                     'INMET nov–dez/2026 completos (backfill RadarAlerta); abr–out/2026 é amostra de snapshots, não total do período. '
                     'SMS só desde 22/10/2026. Registro no Atlas depende de informe/decreto municipal; ausência não prova ausência de evento.'),
        'inmet_vigentes': vigentes, 'inmet_todos': inmet,
        'inmet_por_fenomeno_severidade': [{'fenomeno': k[0], 'severidade': k[1], 'n': v} for k, v in
                                          Counter((r['descricao'], r['severidade']) for r in inmet).most_common()],
        'inmet_por_mes': [{'mes': k, 'n': v} for k, v in sorted(Counter(str(r['inicio'])[:7] for r in inmet).items())],
        'defesa_civil': celular,
        'defesa_civil_por_tipo': [{'tipo': k, 'n': v} for k, v in Counter(r['tipo'] for r in celular).most_common()],
        'cemaden_alertas_registrados': q('SELECT count(*) n FROM alertas_cemaden')[0]['n'],
        'atlas': atlas,
        'atlas_totais': {'registros': len(atlas), 'obitos': sum(r['obitos'] or 0 for r in atlas),
                         'desabrigados': sum(r['desabrigados'] or 0 for r in atlas),
                         'desalojados': sum(r['desalojados'] or 0 for r in atlas),
                         'por_tipo': [{'tipo': k, 'n': v} for k, v in Counter(r['tipo_desastre'] for r in atlas).most_common()]}})

    # ---------- CLIMA / AMBIENTE ----------
    era5 = q('SELECT * FROM era5_diario ORDER BY data')
    era5_mes = defaultdict(list)
    for r in era5: era5_mes[int(r['data'][5:7])].append(r)
    oni = q('SELECT temporada, ano, oni, fase FROM enso_oni ORDER BY ano')
    gravar(a.saida, 'clima.json', {
        'meta': meta('ERA5 via Open-Meteo Archive (reanálise, modelo); NOAA/CPC ONI; CETESB; INPE/BDQueimadas; CPTEC/INPE e INMET (previsões guardadas)',
                     f"ERA5 {era5[0]['data']} a {era5[-1]['data']}; ONI desde 1950",
                     f"{len(era5)} dias ERA5",
                     'ERA5 é modelo, não estação; chuva oficial é ANA/CEMADEN. Não há estação meteorológica pública no município. '
                     'Foco de queimada é pixel quente, não área queimada. Boletim CETESB pode vir defasado de 1–2 dias.'),
        'era5_atual': era5[-1], 'era5_ultimos_90d': era5[-90:],
        'era5_climatologia_mensal': [{'mes': m, 'temp_max_media': round(statistics.mean([r['temp_max'] for r in rs if r['temp_max'] is not None]), 1),
                                      'temp_min_media': round(statistics.mean([r['temp_min'] for r in rs if r['temp_min'] is not None]), 1),
                                      'umidade_media': round(statistics.mean([r['umidade_media'] for r in rs if r['umidade_media'] is not None]), 1),
                                      'vento_max_medio': round(statistics.mean([r['vento_max_kmh'] for r in rs if r['vento_max_kmh'] is not None]), 1),
                                      'n': len(rs)} for m, rs in sorted(era5_mes.items())],
        'era5_extremos': {'maior_temp_max': max(era5, key=lambda r: r['temp_max'] or -99),
                          'menor_temp_min': min(era5, key=lambda r: r['temp_min'] if r['temp_min'] is not None else 99),
                          'maior_vento': max(era5, key=lambda r: r['vento_max_kmh'] or 0)},
        'oni_recente': oni[-24:], 'oni_atual': oni[-1],
        'qualidade_ar': q('SELECT * FROM qualidade_ar_cetesb ORDER BY data_hora'),
        'queimadas': q('SELECT * FROM focos_queimadas_inpe ORDER BY data_hora_gmt'),
        'previsao_cptec': q('SELECT * FROM previsao_cptec ORDER BY data_previsao'),
        'previsao_inmet': q('SELECT * FROM previsao_inmet ORDER BY data_prevista, periodo')})

    # ---------- TERRITÓRIO ----------
    mb = q('SELECT classe_id, classe_nivel1, classe_nivel2, ano, area_ha FROM mapbiomas_cobertura ORDER BY classe_id, ano')
    classes = {}
    for r in mb:
        cl = classes.setdefault(str(r['classe_id']), {'classe_id': r['classe_id'], 'nivel1': r['classe_nivel1'],
                                                      'nivel2': r['classe_nivel2'], 'serie': []})
        cl['serie'].append([r['ano'], round(r['area_ha'], 1)])
    gravar(a.saida, 'territorio.json', {
        'meta': meta('MapBiomas Coleção 11 (1985–2025); IBGE/SIDRA população e PIB; IPVS/SEADE 2022; FBDS APP e hidrografia',
                     '1985–2025', f"{len(classes)} classes MapBiomas",
                     'MapBiomas é classificação de imagem de satélite, com erro próprio por classe. IPVS é retrato de 2022 por setor, aqui agregado ao município.'),
        'mapbiomas': classes,
        'contexto_municipal': q('SELECT * FROM contexto_municipal ORDER BY ano'),
        'ipvs_2022': q('SELECT * FROM ipvs_2022'),
        'fbds': {'rios_simples_trechos': 29389, 'rios_simples_km': 3237.2, 'nascentes': 4995,
                 'massas_dagua': 94, 'app_total_ha': 19073.1, 'app_antropizada_ha': 11262,
                 'app_florestal_ha': 6773, 'app_edificada_ha': 204}})

    # ---------- CATÁLOGO / METODOLOGIA ----------
    tabelas = []
    for r in q("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite%' ORDER BY name"):
        n = c.execute(f"SELECT count(*) FROM {r['name']}").fetchone()[0]
        tabelas.append({'tabela': r['name'], 'registros': n})
    gravar(a.saida, 'catalogo.json', {
        'meta': meta('Inventário do banco de clima de Guaratinguetá (alertas.db)', 'gerado na data acima',
                     f"{len(tabelas)} tabelas", 'Contagens no momento da geração do snapshot.'),
        'tabelas': tabelas})
    print('snapshots gerados em', a.saida)

if __name__ == '__main__':
    main()
