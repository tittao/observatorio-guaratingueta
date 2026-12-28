#!/usr/bin/env python3
"""Semeia data/historico/*.json a partir do banco local alertas.db.

Uso LOCAL, uma vez (e quando uma série nova entrar no banco):
  python3 scripts/coletores/semear_historico.py [--db caminho] [--saeg-csv caminho]

Não roda no GitHub Actions e o banco nunca é commitado. Depois da
semeadura, quem mantém o histórico são os coletores (rapido.py/diario.py)
com merge idempotente — rodar a semeadura de novo sobrescreve o histórico
com o estado do banco, então só rode sabendo disso. A trava de
monotonicidade (comum.py) recusa semear por cima de histórico mais novo
que o banco: se recusar, o banco está velho, não force.
Sem dados pessoais: alertas de celular entram só com data/tipo/texto do
SMS público da Defesa Civil (sem aparelho/remetente).
"""
import argparse
import csv
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import agora_iso, arredondar, gravar_historico  # noqa: E402

DB_PADRAO = os.path.expanduser('~/workspace/user/clima/alertas/alertas.db')
SAEG_PADRAO = os.path.expanduser(
    '~/workspace/user/clima/alertas/fontes/saeg-carta-servicos/'
    'qualidade_agua_mensal_2025_2026.csv')


def meta(fonte, unidades, notas):
    return {'fonte': fonte, 'unidades': unidades, 'notas': notas,
            'semeado_em': agora_iso()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', default=DB_PADRAO)
    ap.add_argument('--saeg-csv', default=SAEG_PADRAO)
    a = ap.parse_args()
    c = sqlite3.connect(f'file:{a.db}?mode=ro', uri=True)
    c.row_factory = sqlite3.Row
    q = lambda sql, *p: [dict(r) for r in c.execute(sql, p)]  # noqa: E731

    # --- chuva ANA + normais ---
    chuva = [[r['data'], arredondar(r['precipitacao_mm'], 1), r['leituras_15min']]
             for r in q('SELECT * FROM chuva_diaria ORDER BY data')]
    normais = q('SELECT * FROM normais_climate_data ORDER BY mes')
    gravar_historico('chuva-ana.json', {
        'meta': meta('ANA, estação telemétrica 58204000 (Paraíba do Sul em Guaratinguetá); '
                     'normais Climate-Data.org 1991–2021 (modelo)',
                     'chuva_mm = mm/dia; leituras_15min = nº de leituras no dia (máx. 96)',
                     'chuva_mm null = dia sem leitura, nunca zero. 2021 e 2022 têm falhas '
                     'longas e não são comparáveis como ano completo.'),
        'colunas': ['data', 'chuva_mm', 'leituras_15min'],
        'dados': chuva, 'normais': normais})
    print('chuva-ana', len(chuva))

    # --- rios ANA ---
    def rio(tabela, colunas):
        return [[r['data']] + [arredondar(r[col], 2) if col != 'leituras' else r[col]
                                for col in colunas[1:]]
                for r in q(f'SELECT * FROM {tabela} ORDER BY data')]
    col_rio = ['data', 'nivel_medio_cm', 'nivel_max_cm', 'nivel_min_cm',
               'vazao_media_m3s', 'vazao_max_m3s', 'leituras']
    col_piagui = ['data', 'nivel_medio_cm', 'nivel_max_cm', 'nivel_min_cm',
                  'vazao_media_m3s', 'vazao_max_m3s', 'chuva_mm', 'leituras']
    gravar_historico('rios-ana.json', {
        'meta': meta('ANA telemetria: 58204000 (Paraíba do Sul) e 58212150 (Piagui, PCH Lavrinhas)',
                     'nível em cm na régua da estação; vazão em m³/s (curva-chave ANA); chuva em mm/dia',
                     'Médias diárias das leituras de 15 min. null = sem leitura no dia.'),
        'series': {
            'paraiba': {'estacao': '58204000', 'nome': 'Rio Paraíba do Sul — ANA 58204000',
                        'colunas': col_rio,
                        'dados': rio('rio_paraiba_ana',
                                     ['data', 'nivel_medio', 'nivel_max', 'nivel_min',
                                      'vazao_media', 'vazao_max', 'leituras'])},
            'piagui': {'estacao': '58212150', 'nome': 'Rio Piagui — ANA 58212150 (PCH Lavrinhas)',
                       'colunas': col_piagui,
                       'dados': rio('rio_piagui_ana',
                                    ['data', 'nivel_medio', 'nivel_max', 'nivel_min',
                                     'vazao_media', 'vazao_max', 'chuva_mm', 'leituras'])}}})
    print('rios-ana ok')

    # --- SIBH (valor bruto, sem conversão) ---
    series = {}
    for pref, nome, tipo in [('2D-067', 'Barragem dos Mottas (Aparecida)', 'flu'),
                             ('2D-006', 'Rio Paraíba do Sul — Rio Comprido', 'flu'),
                             ('D2-088', 'Pluviômetro Rio Comprido', 'plu')]:
        rs = q('SELECT * FROM sibh_medicoes_diarias WHERE prefixo=? ORDER BY data', pref)
        series[pref] = {
            'nome': nome, 'tipo': tipo,
            'estacao': rs[0]['estacao'] if rs else nome,
            'station_prefix_id': rs[0]['station_prefix_id'] if rs else None,
            'colunas': ['data', 'valor', 'valor_max', 'valor_min', 'leituras'],
            'dados': [[r['data'], arredondar(r['valor'], 2), arredondar(r['valor_max'], 2),
                       arredondar(r['valor_min'], 2), r['leituras']] for r in rs]}
    gravar_historico('sibh.json', {
        'meta': meta('SP Águas (ex-DAEE), SIBH — API pública cth.daee.sp.gov.br/sibh',
                     'valor bruto da API, sem conversão (ver notas)',
                     '2D-006: nível em cm. D2-088: chuva do dia em mm (valor = soma do dia). '
                     '2D-067 Mottas: até 2025-07-31 a API devolve nível em cm (~230–430); de '
                     '2025-08-01 em diante devolve cota altimétrica em cm (~57.000 = ~570 m; '
                     'extravasamento 582,14 m). O histórico guarda o bruto; a conversão para '
                     'cota em m (valor/100) só vale para valor > 10000. Antes disso não há '
                     'datum conhecido para converter — cota é null, nunca chute.'),
        'series': series})
    print('sibh', {k: len(v['dados']) for k, v in series.items()})

    # --- reservatórios ONS (só os 4 do eixo) ---
    reserv = {}
    for nome in ('PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'):
        rs = q('SELECT * FROM reservatorios_ons_diario WHERE nome=? ORDER BY data', nome)
        reserv[nome] = {
            'id_reservatorio': rs[0]['id_reservatorio'] if rs else None,
            'colunas': ['data', 'nivel_montante_m', 'volume_util_pct', 'vazao_afluente_m3s',
                        'vazao_defluente_m3s', 'vazao_turbinada_m3s', 'vazao_vertida_m3s',
                        'vazao_natural_m3s'],
            'dados': [[r['data'], arredondar(r['nivel_montante']), arredondar(r['volume_util_pct']),
                       arredondar(r['vazao_afluente']), arredondar(r['vazao_defluente']),
                       arredondar(r['vazao_turbinada']), arredondar(r['vazao_vertida']),
                       arredondar(r['vazao_natural'])] for r in rs]}
    gravar_historico('reservatorios-ons.json', {
        'meta': meta('ONS, dados abertos — base diária consistida (DADOS_HIDROLOGICOS_RES)',
                     'nível em m; volume útil em %; vazões em m³/s',
                     'Só os 4 reservatórios do eixo principal: Paraibuna, Santa Branca e '
                     'Jaguari a montante de Guaratinguetá; Funil a jusante. Volume útil '
                     'negativo ou acima de 100% é o que a fonte publica (cota abaixo/acima '
                     'da faixa útil), não erro de coleta.'),
        'series': reserv})
    print('ons', {k: len(v['dados']) for k, v in reserv.items()})

    # --- CEMADEN diário + acumulados + alertas ---
    coords = {r['nome_estacao']: (r['cod_estacao'], r['latitude'], r['longitude']) for r in
              q('SELECT cod_estacao, nome_estacao, latitude, longitude '
                'FROM cemaden_chuva_horaria GROUP BY nome_estacao')}
    estacoes = {}
    for nome, (cod, lat, lon) in sorted(coords.items()):
        rs = q('SELECT data_local, chuva_mm, leituras FROM cemaden_chuva_diaria '
               'WHERE nome_estacao=? ORDER BY data_local', nome)
        estacoes[nome] = {
            'cod_estacao': cod, 'latitude': lat, 'longitude': lon,
            'colunas_diario': ['data', 'chuva_mm', 'leituras', 'origem'],
            'dados_diario': [[r['data_local'], arredondar(r['chuva_mm']), r['leituras'], 'csv']
                             for r in rs]}
    acumulados = [[r['id_estacao'], r['nome_estacao'], r['data_hora_ultimo_valor'],
                   r['ultimo_valor'], r['acc_1h'], r['acc_3h'], r['acc_6h'], r['acc_12h'],
                   r['acc_24h'], r['acc_48h'], r['acc_72h'], r['acc_96h'], r['coletado_em']]
                  for r in q('SELECT * FROM pluviometros_cemaden '
                             'ORDER BY data_hora_ultimo_valor, id_estacao')]
    alertas_cem = q('SELECT cod_alerta, evento, nivel, status, criado_em, atualizado_em, '
                    'latitude, longitude, primeira_coleta, ultima_coleta FROM alertas_cemaden')
    gravar_historico('cemaden.json', {
        'meta': meta('CEMADEN — pluviômetros automáticos de Guaratinguetá e painel de alertas',
                     'chuva em mm; horários dos acumulados em UTC (como a fonte publica)',
                     'Diário até nov/2026: soma dos CSVs retroativos do Mapa Interativo '
                     '(origem=csv, dia local UTC-3). Depois: derivado das janelas '
                     'acc24h/48h/72h/96h dos acumulados correntes (origem=acc24h_janela, '
                     'janela de 24h a <= 6h da fronteira do dia; o acc1h da fonte vem '
                     'nulo) — não há API pública de histórico. "-" na fonte é null, '
                     'nunca zero. Acumulados correntes guardados por 120 dias.'),
        'estacoes': estacoes,
        'acumulados': {'colunas': ['id_estacao', 'nome_estacao', 'data_hora_ultimo_valor_utc',
                                   'ultimo_valor_mm', 'acc_1h_mm', 'acc_3h_mm', 'acc_6h_mm',
                                   'acc_12h_mm', 'acc_24h_mm', 'acc_48h_mm', 'acc_72h_mm',
                                   'acc_96h_mm', 'coletado_em'],
                       'dados': acumulados},
        'alertas': alertas_cem})
    print('cemaden', {k: len(v['dados_diario']) for k, v in estacoes.items()},
          'acumulados', len(acumulados))

    # --- INMET avisos ---
    avisos = []
    for r in q('SELECT codigo, descricao, severidade, cor, inicio, fim, riscos, instrucoes, '
               'emitido_em, atualizado_em, encerrado, municipios_afetados, microrregioes, '
               'estados, primeira_coleta, ultima_coleta FROM alertas_inmet ORDER BY inicio'):
        for campo in ('riscos', 'instrucoes'):
            try:
                import json as _json
                r[campo] = _json.loads(r[campo]) if r[campo] else None
            except Exception:
                pass
        avisos.append(r)
    gravar_historico('inmet-avisos.json', {
        'meta': meta('INMET, avisos ativos que abrangem Guaratinguetá (geocode 3518404)',
                     'inicio/fim em horário local (BRT), como a API publica em inicio/fim',
                     'ATENÇÃO ao campo de fim: data_fim da API é a meia-noite do dia final; '
                     'o fim real é fim (com hora, ex. 23:59). O coletor usa inicio/fim. '
                     'Abr–out/2026 é amostra de snapshots; nov–dez/2026 completos (backfill).'),
        'avisos': avisos})
    print('inmet', len(avisos))

    # --- ONI, ERA5, CETESB ar, INPE focos, previsões ---
    oni = [[r['temporada'], r['ano'], r['oni'], r['fase']]
           for r in q('SELECT * FROM enso_oni ORDER BY ano, temporada')]
    # ordem cronológica das temporadas dentro do ano
    ordem = {t: i for i, t in enumerate(
        ['DJF', 'JFM', 'FMA', 'MAM', 'AMJ', 'MJJ', 'JJA', 'JAS', 'ASO', 'SON', 'OND', 'NDJ'])}
    oni.sort(key=lambda r: (r[1], ordem.get(r[0], 99)))
    gravar_historico('oni.json', {
        'meta': meta('NOAA/CPC, Oceanic Niño Index (oni.ascii.txt)',
                     'oni = anomalia de TSM Niño 3.4 em °C, média trimestral móvel',
                     'Fase derivada: >= 0,5 El Niño; <= -0,5 La Niña; senão Neutro.'),
        'colunas': ['temporada', 'ano', 'oni', 'fase'], 'dados': oni})

    era5 = [[r['data'], r['temp_max'], r['temp_min'], r['temp_media'], r['umidade_media'],
             r['vento_max_kmh'], arredondar(r['radiacao_mj_m2']), r['chuva_modelo_mm']]
            for r in q('SELECT * FROM era5_diario ORDER BY data')]
    gravar_historico('era5.json', {
        'meta': meta('ERA5 via Open-Meteo Archive (reanálise — modelo, não estação)',
                     'temperaturas °C; umidade %; vento km/h; radiação MJ/m²; chuva do modelo mm',
                     'Não há estação meteorológica pública no município; chuva oficial é '
                     'ANA/CEMADEN. ERA5 entra com defasagem de alguns dias na fonte.'),
        'colunas': ['data', 'temp_max', 'temp_min', 'temp_media', 'umidade_media',
                    'vento_max_kmh', 'radiacao_mj_m2', 'chuva_modelo_mm'],
        'dados': era5})

    cetesb = [[r['data_hora'], r['indice'], r['poluente'], r['coletado_em']]
              for r in q('SELECT * FROM qualidade_ar_cetesb ORDER BY data_hora')]
    gravar_historico('cetesb-ar.json', {
        'meta': meta('CETESB, boletim de qualidade do ar — estação Guaratinguetá',
                     'indice = IQAr (adimensional); poluente dominante',
                     '"--" na fonte é sem leitura: não grava registro, nunca zero. '
                     'Boletim pode vir defasado de 1–2 dias.'),
        'estacao': 'Guaratinguetá',
        'colunas': ['data_hora', 'indice', 'poluente', 'coletado_em'], 'dados': cetesb})

    focos = q('SELECT id, data_hora_gmt, latitude, longitude, satelite, dias_sem_chuva, '
              'precipitacao, risco_fogo, bioma, frp FROM focos_queimadas_inpe '
              'ORDER BY data_hora_gmt')
    gravar_historico('inpe-focos.json', {
        'meta': meta('INPE/BDQueimadas, focos de calor no município (IBGE 3518404)',
                     'data_hora_gmt em GMT; frp em MW; risco_fogo 0–1',
                     'Foco é pixel quente detectado por satélite, não área queimada. '
                     'Ausência de foco não prova ausência de fogo (nuvem, horário da passagem).'),
        'focos': focos})

    previsoes = {
        'meta': meta('Previsões guardadas: CPTEC/INPE (cidade 2238), INMET (3518404) e '
                     'Open-Meteo Forecast diária',
                     'temperaturas °C; chuva mm; probabilidade %',
                     'Cada linha é o que foi previsto no dia da coleta — serve para conferir '
                     'previsão × medido depois. Não é observação.'),
        'cptec': q('SELECT * FROM previsao_cptec ORDER BY data_coleta, data_previsao'),
        'inmet': q('SELECT * FROM previsao_inmet ORDER BY data_coleta, data_prevista, periodo'),
        'openmeteo': []}
    tabelas = {r['name'] for r in q("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'previsao_historica_openmeteo' in tabelas:
        previsoes['openmeteo'] = [
            {'data_coleta': r['data'], 'data_prevista': r['data'],
             'temp_max': r['temp_max'], 'temp_min': r['temp_min'],
             'chuva_prevista_mm': r['chuva_prevista_mm'],
             'prob_chuva_max': r['prob_chuva_max']}
            for r in q('SELECT data, temp_max, temp_min, chuva_prevista_mm, '
                       'prob_chuva_max FROM previsao_historica_openmeteo '
                       'ORDER BY data')]
    gravar_historico('previsoes.json', previsoes)
    print('oni', len(oni), 'era5', len(era5), 'cetesb', len(cetesb), 'focos', len(focos),
          'previsoes', len(previsoes['cptec']), len(previsoes['inmet']),
          len(previsoes['openmeteo']))

    # --- SAEG qualidade mensal (CSV consolidado dos PDFs) ---
    saeg = []
    if os.path.exists(a.saeg_csv):
        with open(a.saeg_csv, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                def num(v):
                    try:
                        return float(v)
                    except (TypeError, ValueError):
                        return v
                saeg.append({'ano': int(r['ano']), 'mes': int(r['mes']),
                             'sistema': r['sistema'],
                             'aluminio': num(r['aluminio']), 'cloro': num(r['cloro']),
                             'coli_fecal': r['coli_fecal'], 'coli_total': r['coli_total'],
                             'cor': num(r['cor']), 'ferro': num(r['ferro']),
                             'fluoreto': num(r['fluoreto']), 'ph': num(r['ph'])})
    gravar_historico('saeg-qualidade.json', {
        'meta': meta('SAEG, relatórios mensais de qualidade da água distribuída '
                     '(saeg.net.br/qualidade-de-agua)',
                     'mg/L (alumínio, cloro, ferro, fluoreto); cor uH; pH adimensional; '
                     'coliformes Ausência/Presença',
                     'Semeado da consolidação dos PDFs jan/2025–dez/2026 (nov/2025 não '
                     'consta na listagem da SAEG). Mês novo entra pelo coletor diário '
                     'quando o PDF aparece na página.'),
        'registros': saeg})
    print('saeg', len(saeg))

    # --- referências estáticas/anuais (snapshot territorio/alertas) ---
    atlas = q('SELECT protocolo, data_evento, cod_cobrade, tipo_desastre, obitos, '
              'desabrigados, desalojados, danos_materiais FROM desastres_atlas')
    for r in atlas:
        # Grafia errada na fonte capturada (v1.6): não reintroduzir
        if (r['tipo_desastre'] or '').strip().lower() in (
                'inundaes', 'inundação', 'inundacao'):
            r['tipo_desastre'] = 'Inundações'
        dd, mm, aa = r['data_evento'].split('/')
        r['data_iso'] = f'{aa}-{mm}-{dd}'
        # danos_materiais veio multiplicado por 100 na importação (ver gerar_snapshots antigo)
        if r['danos_materiais'] and r['danos_materiais'] > 1e8:
            r['danos_materiais'] = round(r['danos_materiais'] / 100, 2)
    atlas.sort(key=lambda r: r['data_iso'])
    mb = {}
    for r in q('SELECT classe_id, classe_nivel1, classe_nivel2, ano, area_ha '
               'FROM mapbiomas_cobertura ORDER BY classe_id, ano'):
        cl = mb.setdefault(str(r['classe_id']),
                           {'classe_id': r['classe_id'], 'nivel1': r['classe_nivel1'],
                            'nivel2': r['classe_nivel2'], 'serie': []})
        cl['serie'].append([r['ano'], round(r['area_ha'], 1)])
    gravar_historico('referencias.json', {
        'meta': meta('Referências estáticas/anuais: Atlas de Desastres, SMS Defesa Civil '
                     '(só texto público), MapBiomas, IBGE, IPVS/SEADE, FBDS, CETESB água',
                     'ver cada bloco',
                     'Atualização manual/anual — nenhum coletor automático mexe aqui. '
                     'SMS sem aparelho/remetente (sem dado pessoal).'),
        'atlas': atlas,
        'defesa_civil': q('SELECT data_hora, tipo, texto FROM alertas_celular '
                          'ORDER BY data_hora'),
        'mapbiomas': mb,
        'contexto_municipal': q('SELECT * FROM contexto_municipal ORDER BY ano'),
        'ipvs_2022': q('SELECT * FROM ipvs_2022'),
        'fbds': {'rios_simples_trechos': 29389, 'rios_simples_km': 3237.2, 'nascentes': 4995,
                 'massas_dagua': 94, 'app_total_ha': 19073.1, 'app_antropizada_ha': 11262,
                 'app_florestal_ha': 6773, 'app_edificada_ha': 204},
        'qualidade_agua_cetesb': {
            'indices': q('SELECT * FROM qualidade_agua_cetesb_indices'),
            'pontos': q('SELECT * FROM qualidade_agua_cetesb_pontos')}})
    print('referencias ok')
    c.close()


if __name__ == '__main__':
    main()
