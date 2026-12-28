#!/usr/bin/env python3
"""Controle de qualidade (QC) pluviométrico automatizado.

Finalidade: marcar dias/meses suspeitos das séries diárias de chuva
(ANA 58204000 + pluviômetros CEMADEN) por consistência temporal e
espacial, no espírito do controle de qualidade de séries
pluviométricas da OMM (Guia de Instrumentos e Métodos de Observação,
WMO-No. 8: consistência interna, temporal e espacial) e da ANA.
Os limiares numéricos abaixo são deste observatório, declarados em
REGRAS e publicados no snapshot — não são limiares oficiais da
OMM/ANA, e "suspeito" é marca de qualidade, não sentença: o dado
bruto nunca é apagado nem corrigido aqui; quem consome decide
excluir da estatística (gerar_snapshots.py exclui de sequência seca,
climatologia mensal e recordes, com antes/depois calculável).

Entradas: séries diárias por estação, {estacao: [(data, mm), ...]}
(aceita também dict {data: mm}, listas [data, mm, ...] e dicts
{'data': ..., 'mm': ...}; mm None = sem leitura, nunca zero).
Saídas: dict JSON-serializável com regras, ocorrências (regra,
período, motivo e evidência numérica), dias_suspeitos e
meses_suspeitos por estação, cada um com qualidade='suspeito'.

Regras automáticas:
1. sequencia_zero_estacao_chuvosa — mais de 30 dias consecutivos
   com mm < 0,2 (zero pluviométrico), com pelo menos metade dos
   dias na estação chuvosa local (out–mar, normais >= 154 mm/mês),
   divergindo das vizinhas: pelo menos 2 vizinhas com cobertura
   >= 80% do período somando >= 20 mm e >= 5 dias de chuva no mesmo
   período (ou 1 vizinha única somando >= 50 mm). Sem vizinha com
   cobertura, a regra não dispara — ausência de referência não é
   evidência (o caso ANA 2019 entra pela lista fixa auditada).
2. gotejamento_continuo — mais de 10 dias consecutivos todos entre
   0,2 e 3,0 mm/dia: assinatura clássica de obstrução parcial /
   sub-registro (chuva convectiva local não goteja uniforme por
   semanas sem um dia > 3 mm). A evidência traz o total das
   vizinhas no período para leitura, mas a regra é temporal.
3. desvio_mensal_mediana_vizinhas — total do mês (mês com >= 25
   dias de leitura, mesmo critério de mês válido do snapshot)
   desviando mais de 50% da mediana das vizinhas (leave-one-out:
   a estação não entra na própria referência), com mediana de
   referência >= 50 mm (mês seco: desvio percentual de total
   pequeno é ruído) e vizinhas coerentes entre si (maior/menor
   total <= 2). Sem coerência, a mediana não é referência
   confiável — duas estações falhando juntas (ex.: nov/2026,
   Esperança e São Benedito baixas) fariam a regra ingênua marcar
   as estações boas; nesses meses só disparam as regras 1/2 e a
   lista fixa.

Além das automáticas, PERIODOS_SUSPEITOS_CONHECIDOS é a lista fixa
auditada (auditoria de 28/12/2026): períodos já examinados à mão,
com motivo, que entram mesmo quando a regra automática não tem
referência para disparar. Mês com qualquer dia suspeito é mês
suspeito (o total mensal está contaminado e não é comparável);
dias_suspeitos/dias_com_leitura dizem se a contaminação é parcial
ou do mês inteiro.

Uso offline (auditoria, sem rede, sem tocar data/):
    python3 scripts/coletores/qc.py [--historico data/historico]
Somente biblioteca padrão.
"""
import argparse
import calendar
import json
import os
import statistics
from collections import defaultdict
from datetime import date, timedelta

# Nome canônico da estação ANA nas séries de QC (as CEMADEN usam o
# nome da estação como vem no histórico/snapshot).
ESTACAO_ANA = 'ANA 58204000'

REGRAS = {
    'limiar_chuva_mm': 0.2,
    'meses_estacao_chuvosa': [10, 11, 12, 1, 2, 3],
    'sequencia_zero': {
        'dias_minimos': 31,  # ">30 dias"
        'fracao_minima_estacao_chuvosa': 0.5,
        'vizinhas_divergentes_minimas': 2,
        'vizinha_cobertura_minima': 0.8,
        'vizinha_total_minimo_mm': 20.0,
        'vizinha_dias_chuva_minimos': 5,
        'vizinha_unica_total_minimo_mm': 50.0,
    },
    'gotejamento': {
        'dias_minimos': 11,  # ">10 dias"
        'faixa_mm_dia': [0.2, 3.0],
    },
    'desvio_mensal': {
        'desvio_maximo_pct': 50.0,
        'min_dias_leitura_mes': 25,
        'vizinhas_minimas': 2,
        'mediana_referencia_minima_mm': 50.0,
        'coerencia_vizinhas_max_min': 2.0,
    },
}

# Lista fixa auditada (28/12/2026). Motivos com os números conferidos
# no histórico versionado; período fechado nas duas pontas. Ao
# acrescentar período, registrar motivo e evidência — nunca só a data.
PERIODOS_SUSPEITOS_CONHECIDOS = [
    {
        'estacao': ESTACAO_ANA,
        'inicio': '2019-09-01', 'fim': '2019-11-30',
        'motivo': ('Trimestre set–nov/2019 com 0,4 mm no total e '
                   'sequência de 81 dias sem chuva (05/09–24/11) em '
                   'plena estação chuvosa (normais do trimestre somam '
                   '465 mm), com leituras telemétricas presentes: zero '
                   'medido, não ausência de leitura. Provável '
                   'obstrução/falha do pluviômetro. Sem vizinha '
                   'CEMADEN na época (série começa em dez/2019), por '
                   'isso a regra automática de divergência não tem '
                   'referência e o período entra pela auditoria.'),
    },
    {
        'estacao': 'Parque Santa Luzia',
        'inicio': '2021-12-01', 'fim': '2022-03-10',
        'motivo': ('100 dias consecutivos de zero (01/12/2021–'
                   '10/03/2022) na estação chuvosa, enquanto Jardim '
                   'Esperança somou 183,6 mm e Jardim São Benedito '
                   '691,1 mm no mesmo período; volta a registrar em '
                   '11/03/2022 (12,0 mm). Provável obstrução/falha '
                   'do pluviômetro.'),
    },
    {
        'estacao': 'Jardim São Benedito',
        'inicio': '2024-02-01', 'fim': '2024-02-29',
        'motivo': ('Fev/2024 sub-registrado: 119,5 mm no mês contra '
                   '340,4 mm da ANA e 265,0 mm de Parque Santa Luzia '
                   '(desvio de -60,5% da mediana das vizinhas); maior '
                   'dia de 12,1 mm, e 10,4 mm em 21/02, dia dos '
                   '120,8 mm da ANA. Provável obstrução parcial.'),
    },
    {
        'estacao': 'Jardim São Benedito',
        'inicio': '2026-11-01', 'fim': '2026-11-30',
        'motivo': ('Nov/2026 em gotejamento: 30 dias seguidos entre '
                   '0,2 e 2,4 mm/dia, total de 49,0 mm contra '
                   '296,8 mm da ANA e 261,1 mm de Parque Santa '
                   'Luzia. Provável obstrução parcial.'),
    },
    {
        'estacao': 'Jardim Esperança',
        'inicio': '2026-01-01', 'fim': '2026-12-31',
        'motivo': ('Sub-registro persistente em 2026: fev–nov/2026 '
                   'somou 290,0 mm contra 1.116,3 mm de Jardim São '
                   'Benedito e 1.341,0 mm de Parque Santa Luzia no '
                   'mesmo trecho, com sequências repetidas de '
                   'gotejamento (0,2–3,0 mm/dia por mais de 10 dias). '
                   'Jan/2026 teve total próximo ao das vizinhas, mas '
                   'o período auditado é o ano inteiro; a marca de '
                   'janeiro é conservadora e declarada.'),
    },
]


def _data(valor):
    return date.fromisoformat(str(valor)[:10])


def _normalizar(serie):
    """{data_iso: mm|None} a partir dos formatos aceitos."""
    saida = {}
    if isinstance(serie, dict):
        itens = serie.items()
    else:
        itens = []
        for item in serie or []:
            if isinstance(item, dict):
                itens.append((item.get('data'), item.get('mm')))
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                itens.append((item[0], item[1]))
    for data_iso, mm in itens:
        if data_iso is None:
            continue
        saida[str(data_iso)[:10]] = mm
    return saida


def _sequencias(serie, pred):
    """Sequências máximas de dias corridos (calendário) satisfazendo
    pred(mm); dia sem leitura ou buraco no calendário quebra."""
    sequencias, atual, anterior = [], [], None
    for data_iso in sorted(serie):
        dia, mm = _data(data_iso), serie[data_iso]
        if mm is not None and pred(mm):
            if atual and anterior is not None and (dia - anterior).days == 1:
                atual.append(dia)
            else:
                if atual:
                    sequencias.append(atual)
                atual = [dia]
        else:
            if atual:
                sequencias.append(atual)
            atual = []
        anterior = dia
    if atual:
        sequencias.append(atual)
    return sequencias


def _vizinhas_no_periodo(series, estacao, inicio, fim):
    """Evidência das vizinhas no período: cobertura, total, dias de
    chuva. Só vizinha com alguma leitura no período entra."""
    dias_periodo = (fim - inicio).days + 1
    evidencias = {}
    for outra, serie in series.items():
        if outra == estacao:
            continue
        valores = [serie.get(str(inicio + timedelta(days=i)))
                   for i in range(dias_periodo)]
        com_leitura = [v for v in valores if v is not None]
        if not com_leitura:
            continue
        evidencias[outra] = {
            'dias_com_leitura': len(com_leitura),
            'cobertura': round(len(com_leitura) / dias_periodo, 3),
            'total_mm': round(sum(com_leitura), 1),
            'dias_chuva': sum(1 for v in com_leitura
                              if v >= REGRAS['limiar_chuva_mm']),
        }
    return evidencias


def _ocorrencia(estacao, regra, origem, inicio, fim, motivo, evidencia):
    return {'estacao': estacao, 'regra': regra, 'origem': origem,
            'qualidade': 'suspeito',
            'inicio': str(inicio), 'fim': str(fim),
            'dias_periodo': (fim - inicio).days + 1,
            'motivo': motivo, 'evidencia': evidencia}


def avaliar(series_por_estacao,
            periodos_conhecidos=PERIODOS_SUSPEITOS_CONHECIDOS):
    """Roda as regras automáticas + lista fixa sobre as séries.

    Devolve o dict descrito no cabeçalho. Não altera as séries de
    entrada nem apaga dado: só marca."""
    series = {nome: _normalizar(serie)
              for nome, serie in (series_por_estacao or {}).items()}
    ocorrencias = []
    # (estacao, data_iso) -> {'regras': set, 'motivos': [..]}
    marcados = defaultdict(lambda: {'regras': set(), 'motivos': []})

    def marcar(estacao, dias, regra, motivo):
        serie = series.get(estacao, {})
        for dia in dias:
            data_iso = str(dia)
            if serie.get(data_iso) is None:
                continue  # sem leitura já é ausência, não suspeito
            marca = marcados[(estacao, data_iso)]
            marca['regras'].add(regra)
            if motivo not in marca['motivos']:
                marca['motivos'].append(motivo)

    limiar = REGRAS['limiar_chuva_mm']

    for estacao, serie in sorted(series.items()):
        # --- Regra 1: sequência zero na estação chuvosa, divergente
        regra_zero = REGRAS['sequencia_zero']
        for seq in _sequencias(serie, lambda mm: mm < limiar):
            if len(seq) < regra_zero['dias_minimos']:
                continue
            meses_chuvosos = set(REGRAS['meses_estacao_chuvosa'])
            fracao_chuvosa = (sum(1 for dia in seq
                                  if dia.month in meses_chuvosos)
                              / len(seq))
            if fracao_chuvosa < regra_zero['fracao_minima_estacao_chuvosa']:
                continue
            vizinhas = _vizinhas_no_periodo(series, estacao,
                                            seq[0], seq[-1])
            divergentes = {
                nome: ev for nome, ev in vizinhas.items()
                if ev['cobertura'] >= regra_zero['vizinha_cobertura_minima']
                and ev['total_mm'] >= regra_zero['vizinha_total_minimo_mm']
                and ev['dias_chuva']
                >= regra_zero['vizinha_dias_chuva_minimos']}
            unica_forte = (
                len(divergentes) == 1
                and next(iter(divergentes.values()))['total_mm']
                >= regra_zero['vizinha_unica_total_minimo_mm'])
            if (len(divergentes)
                    < regra_zero['vizinhas_divergentes_minimas']
                    and not unica_forte):
                continue
            motivo = (
                f'{len(seq)} dias consecutivos sem chuva '
                f'(< {limiar} mm/dia) na estação chuvosa, divergindo '
                f'das vizinhas ('
                + '; '.join(f"{nome}: {ev['total_mm']} mm em "
                            f"{ev['dias_chuva']} dias de chuva"
                            for nome, ev in sorted(divergentes.items()))
                + ' no mesmo período): provável obstrução/falha do '
                  'pluviômetro, não seca.')
            ocorrencias.append(_ocorrencia(
                estacao, 'sequencia_zero_estacao_chuvosa', 'automatica',
                seq[0], seq[-1], motivo,
                {'dias_zero': len(seq),
                 'fracao_estacao_chuvosa': round(fracao_chuvosa, 3),
                 'vizinhas': vizinhas}))
            marcar(estacao, seq, 'sequencia_zero_estacao_chuvosa', motivo)

        # --- Regra 2: gotejamento contínuo
        regra_gota = REGRAS['gotejamento']
        faixa_min, faixa_max = regra_gota['faixa_mm_dia']
        for seq in _sequencias(
                serie, lambda mm: faixa_min <= mm <= faixa_max):
            if len(seq) < regra_gota['dias_minimos']:
                continue
            total = round(sum(serie[str(dia)] for dia in seq), 1)
            vizinhas = _vizinhas_no_periodo(series, estacao,
                                            seq[0], seq[-1])
            motivo = (
                f'Gotejamento contínuo: {len(seq)} dias seguidos '
                f'entre {faixa_min} e {faixa_max} mm/dia (total '
                f'{total} mm, nenhum dia acima de {faixa_max} mm): '
                f'assinatura de obstrução parcial/sub-registro.')
            ocorrencias.append(_ocorrencia(
                estacao, 'gotejamento_continuo', 'automatica',
                seq[0], seq[-1], motivo,
                {'dias_gotejamento': len(seq), 'total_mm': total,
                 'vizinhas': vizinhas}))
            marcar(estacao, seq, 'gotejamento_continuo', motivo)

    # --- Regra 3: desvio mensal vs mediana das vizinhas
    regra_mes = REGRAS['desvio_mensal']
    totais_mes = {}  # (estacao, ano, mes) -> (total, dias_com_leitura)
    for estacao, serie in series.items():
        por_mes = defaultdict(list)
        for data_iso, mm in serie.items():
            if mm is not None:
                por_mes[(int(data_iso[:4]), int(data_iso[5:7]))].append(mm)
        for (ano, mes), valores in por_mes.items():
            if len(valores) >= regra_mes['min_dias_leitura_mes']:
                totais_mes[(estacao, ano, mes)] = (
                    round(sum(valores), 1), len(valores))
    meses_todas = sorted({(ano, mes) for _, ano, mes in totais_mes})
    for ano, mes in meses_todas:
        presentes = {estacao: totais_mes[(estacao, ano, mes)]
                     for estacao in series
                     if (estacao, ano, mes) in totais_mes}
        for estacao, (total, dias_leitura) in sorted(presentes.items()):
            vizinhas = {nome: valor[0] for nome, valor in presentes.items()
                        if nome != estacao}
            if len(vizinhas) < regra_mes['vizinhas_minimas']:
                continue
            mediana = statistics.median(vizinhas.values())
            if mediana < regra_mes['mediana_referencia_minima_mm']:
                continue
            menor, maior = min(vizinhas.values()), max(vizinhas.values())
            # Vizinhas incoerentes (uma falhando, outra não): a
            # mediana não é referência e a regra se cala neste mês.
            if menor <= 0 or maior / menor > regra_mes[
                    'coerencia_vizinhas_max_min']:
                continue
            desvio_pct = 100 * (total - mediana) / mediana
            if abs(desvio_pct) <= regra_mes['desvio_maximo_pct']:
                continue
            inicio = date(ano, mes, 1)
            fim = date(ano, mes, calendar.monthrange(ano, mes)[1])
            motivo = (
                f'Total mensal de {total} mm desvia '
                f'{desvio_pct:+.1f}% da mediana das vizinhas '
                f'({round(mediana, 1)} mm; vizinhas: '
                + ', '.join(f'{nome} {valor} mm'
                            for nome, valor in sorted(vizinhas.items()))
                + '): inconsistência espacial, mês suspeito.')
            ocorrencias.append(_ocorrencia(
                estacao, 'desvio_mensal_mediana_vizinhas', 'automatica',
                inicio, fim, motivo,
                {'ano': ano, 'mes': mes, 'total_mm': total,
                 'dias_com_leitura': dias_leitura,
                 'mediana_vizinhas_mm': round(mediana, 1),
                 'desvio_pct': round(desvio_pct, 1),
                 'totais_vizinhas_mm': vizinhas}))
            marcar(estacao,
                   [inicio + timedelta(days=i)
                    for i in range((fim - inicio).days + 1)],
                   'desvio_mensal_mediana_vizinhas', motivo)

    # --- Lista fixa auditada
    for periodo in periodos_conhecidos or []:
        estacao = periodo['estacao']
        if estacao not in series:
            continue
        inicio, fim = _data(periodo['inicio']), _data(periodo['fim'])
        dias = [inicio + timedelta(days=i)
                for i in range((fim - inicio).days + 1)]
        dias_marcados = sum(1 for dia in dias
                            if series[estacao].get(str(dia)) is not None)
        ocorrencias.append(_ocorrencia(
            estacao, 'periodo_suspeito_conhecido',
            'lista_fixa_auditada', inicio, fim, periodo['motivo'],
            {'dias_com_leitura_marcados': dias_marcados,
             'vizinhas': _vizinhas_no_periodo(series, estacao,
                                              inicio, fim)}))
        marcar(estacao, dias, 'periodo_suspeito_conhecido',
               periodo['motivo'])

    ocorrencias.sort(key=lambda o: (o['estacao'], o['inicio'],
                                    o['regra']))

    dias_suspeitos, meses_suspeitos, resumo = {}, {}, {}
    for estacao, serie in sorted(series.items()):
        dias = [{'data': data_iso, 'qualidade': 'suspeito',
                 'regras': sorted(marca['regras']),
                 'motivos': marca['motivos']}
                for (nome, data_iso), marca in sorted(marcados.items())
                if nome == estacao]
        dias_suspeitos[estacao] = dias
        por_mes = defaultdict(list)
        for dia in dias:
            por_mes[(int(dia['data'][:4]), int(dia['data'][5:7]))].append(dia)
        meses = []
        for (ano, mes), dias_mes in sorted(por_mes.items()):
            dias_com_leitura = sum(
                1 for data_iso, mm in serie.items()
                if mm is not None and int(data_iso[:4]) == ano
                and int(data_iso[5:7]) == mes)
            meses.append({
                'ano': ano, 'mes': mes, 'qualidade': 'suspeito',
                'dias_suspeitos': len(dias_mes),
                'dias_com_leitura': dias_com_leitura,
                'regras': sorted({regra for dia in dias_mes
                                  for regra in dia['regras']}),
                'motivos': list(dict.fromkeys(
                    motivo for dia in dias_mes
                    for motivo in dia['motivos']))})
        meses_suspeitos[estacao] = meses
        resumo[estacao] = {
            'dias_com_leitura': sum(1 for mm in serie.values()
                                    if mm is not None),
            'dias_suspeitos': len(dias),
            'meses_suspeitos': len(meses),
            'ocorrencias': sum(1 for o in ocorrencias
                               if o['estacao'] == estacao),
        }

    return {
        'metodo': ('QC pluviométrico automatizado: consistência '
                   'temporal (sequência zero na estação chuvosa, '
                   'gotejamento contínuo) e espacial (desvio mensal '
                   'vs mediana das vizinhas), no espírito do controle '
                   'de qualidade OMM (WMO-No. 8) / ANA, com limiares '
                   'locais declarados em regras, mais lista fixa '
                   'auditada de períodos conhecidos. Suspeito é '
                   'marca de qualidade: dado bruto preservado, '
                   'exclusão só das estatísticas declaradas.'),
        'regras': REGRAS,
        'periodos_suspeitos_conhecidos': [
            dict(p) for p in (periodos_conhecidos or [])],
        'ocorrencias': ocorrencias,
        'dias_suspeitos': dias_suspeitos,
        'meses_suspeitos': meses_suspeitos,
        'resumo': resumo,
    }


def dias_suspeitos_set(resultado, estacao):
    """Conjunto de datas ISO suspeitas da estação (para exclusão)."""
    return {dia['data'] for dia in
            (resultado or {}).get('dias_suspeitos', {}).get(estacao, [])}


def meses_suspeitos_set(resultado, estacao):
    """Conjunto de (ano, mes) suspeitos da estação."""
    return {(mes['ano'], mes['mes']) for mes in
            (resultado or {}).get('meses_suspeitos', {}).get(estacao, [])}


def _series_do_historico(historico):
    """Séries ANA + CEMADEN do histórico versionado (auditoria CLI e
    gerar_snapshots.py compartilham o mesmo formato de entrada)."""
    series = {}
    caminho_ana = os.path.join(historico, 'chuva-ana.json')
    if os.path.exists(caminho_ana):
        with open(caminho_ana, encoding='utf-8') as f:
            series[ESTACAO_ANA] = json.load(f)['dados']
    caminho_cem = os.path.join(historico, 'cemaden.json')
    if os.path.exists(caminho_cem):
        with open(caminho_cem, encoding='utf-8') as f:
            for nome, estacao in json.load(f)['estacoes'].items():
                series[nome] = estacao['dados_diario']
    return series


def main():
    raiz = os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    ap = argparse.ArgumentParser(
        description='QC pluviométrico offline sobre o histórico')
    ap.add_argument('--historico',
                    default=os.path.join(raiz, 'data', 'historico'))
    ap.add_argument('--completo', action='store_true',
                    help='imprime o resultado inteiro (dias/meses), '
                         'não só resumo e ocorrências')
    a = ap.parse_args()
    resultado = avaliar(_series_do_historico(a.historico))
    if not a.completo:
        resultado = {chave: resultado[chave] for chave in
                     ('metodo', 'regras', 'ocorrencias', 'resumo')}
    print(json.dumps(resultado, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
