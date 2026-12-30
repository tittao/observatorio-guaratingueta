#!/usr/bin/env python3
"""Cruzamentos da v1.21 Beta (parecer técnico de 29/12/2026, itens 4 e 7).

Três produtos, todos calculados só de bases que já estão no
repositório e conversam entre si:

1. dist_paraiba_m: distância do centroide de cada setor à calha larga
   do rio Paraíba do Sul, separada da dist_rio_m (distância a qualquer
   curso de água da hidrografia FBDS). A camada FBDS não traz nome de
   rio, então a calha do Paraíba é identificada por regra declarada:
   polígonos de curso largo (rios-duplos, AREA_HA >= 40 ha). São dois
   polígonos (49,2 ha e 142,3 ha); o maior contém a estação ANA
   58204000 na sua borda (distância calculada e impressa na conferência
   do script) e os dois correm pelo vale de oeste a leste. Os demais 16
   polígonos têm no máximo 5,6 ha (trechos largos de afluentes). A
   distância é ao polígono da calha, não a um eixo desenhado.
   Saída: propriedade dist_paraiba_m em setores.geojson e em
   setores-2022.geojson.

2. Risco hidro social por setor (data/risco-hidro-social.json):
   IRHSU = wA*AMEACA + wE*EXPOSICAO + wV*VULNERABILIDADE, com
   AMEACA = 1 - (1-frac_inundacao_ig)*(1-frac_escorregamento_ig)*
   (1-frac_mancha_mottas_c1): fração da área do setor sob alguma das
   três camadas de ameaça já publicadas, combinadas por união
   probabilística (aproximação declarada, porque a sobreposição exata
   entre as camadas não é publicada);
   EXPOSICAO = pessoas * AMEACA (interpolação areal, mesmo método do
   teste de racismo ambiental), normalizada pelo maior setor;
   VULNERABILIDADE = renda mediana do responsável invertida e
   normalizada entre o menor e o maior valor dos setores com renda.
   VULNERABILIDADE = média de três subcomponentes publicados por
   setor: renda mediana do responsável invertida e normalizada,
   fração de domicílios sem esgoto em rede e taxa de analfabetismo de
   15 anos ou mais (os dois últimos entram na malha de setores nesta
   versão, do Agregado por Setores do Censo 2022 processado por
   scripts/censo2022/processar_setores.py). Pesos pelo método CRITIC
   (Diakoulaki, Mavrotas e Papayannakis, 1995), calculados dos
   próprios setores, nunca decretados: C_j = sigma_j * soma_k(1 - r_jk)
   e w_j = C_j / soma(C). Desvios, correlações e pesos saem no JSON.
   A entropia de Shannon foi calculada como diagnóstico e fica
   registrada no JSON: ela mede uniformidade das parcelas e quase
   anula componente homogêneo entre setores (a vulnerabilidade ficou
   com cerca de 3%), mesmo quando o componente varia em termos
   absolutos; o CRITIC foi o método adotado porque pondera contraste
   (sigma) e não redundância (1 - r) entre componentes. Setor sem
   algum subcomponente fica fora do índice (irhsu null), com contagem
   e população declaradas. Classes por quintil entre os setores
   válidos: classes relativas, não risco absoluto.

3. Prioridade de restauração de APP (data/restauracao-prioridade.json):
   síntese municipal calculada das tabulações da própria ACEVP já
   publicadas em data/fontes.json e dos atributos preservados da
   camada de prioridade: APP total, APP em floresta e em pastagem
   (déficit principal), APP com potencial alto ou muito alto, bacias
   prioritárias da ACEVP e recorrência de alagamento por bacia
   nomeada dos pontos críticos do Plano de Macrodrenagem. O
   cruzamento espacial fino (polígono de APP vezes polígono de risco
   do IG, e ponto crítico georreferenciado) NÃO é calculado, por duas
   razões verificadas e declaradas no JSON: a geometria web da camada
   de prioridade foi simplificada a ponto de a área geométrica somar
   23,9 ha contra 6.132,5 ha do atributo area_ha da fonte, sem tocar a
   camada de risco em nenhum polígono; e os pontos críticos do plano
   não têm coordenadas (o Atlas também não tem geografia por evento).
   A rota de fechamento fica declarada.

Projeção métrica aproximada local: a mesma dos cruzamentos espaciais
da v1.15 (equiretangular centrada no município). Biblioteca padrão e
shapely. Uso: python3 scripts/cruzamentos_v121.py
"""
import json
import math
import os
import re
import unicodedata
from collections import Counter

from shapely.affinity import scale
from shapely.geometry import Point, shape
from shapely.ops import unary_union
from shapely.validation import make_valid

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(RAIZ, 'data', 'geografia')
DATA = os.path.join(RAIZ, 'data')
LAT0, LON0 = -22.81, -45.19
KX = 111320 * math.cos(math.radians(LAT0))
KY = 110540.0


def proj(g):
    return scale(g, xfact=KX, yfact=KY, origin=(LON0, LAT0))


def fix(g):
    return g if g.is_valid else make_valid(g)


def ler_geo(nome):
    with open(os.path.join(GEO, nome), encoding='utf-8') as f:
        return json.load(f)


def ler_data(nome):
    with open(os.path.join(DATA, nome), encoding='utf-8') as f:
        return json.load(f)


def pesos_entropia(colunas):
    """colunas: k listas de n valores >= 0. Devolve (pesos, entropias)
    pelo método da entropia de Shannon."""
    n = len(colunas[0])
    entropias = []
    for col in colunas:
        total = sum(col)
        if total <= 0:
            entropias.append(1.0)
            continue
        e = 0.0
        for v in col:
            if v > 0:
                p = v / total
                e -= p * math.log(p)
        entropias.append(e / math.log(n))
    folgas = [1.0 - e for e in entropias]
    soma = sum(folgas)
    if soma <= 0:
        return [1.0 / len(colunas)] * len(colunas), entropias
    return [f / soma for f in folgas], entropias


def norm(s):
    s = unicodedata.normalize('NFD', s or '')
    return ''.join(c for c in s
                   if unicodedata.category(c) != 'Mn').upper().strip()



# ---------------- 1. Distância à calha do Paraíba ----------------
def distancia_paraiba():
    duplos = ler_geo('rios-duplos.geojson')
    calha_feats = [f for f in duplos['features']
                   if (f['properties'].get('AREA_HA') or 0) >= 40]
    calha = unary_union([fix(proj(shape(f['geometry'])))
                         for f in calha_feats])
    est = ler_geo('estacoes-snirh.geojson')
    alvo = [f for f in est['features']
            if f['properties'].get('codigo') == '58204000'][0]
    dist_estacao = proj(Point(alvo['geometry']['coordinates'])).distance(calha)
    print(f'[paraiba] polígonos da calha: {len(calha_feats)}; distância da estação 58204000 à calha: {dist_estacao:.0f} m')
    for nome, compacto in (('setores.geojson', True),
                           ('setores-2022.geojson', False)):
        g = ler_geo(nome)
        for f in g['features']:
            cen = fix(proj(shape(f['geometry']))).centroid
            f['properties']['dist_paraiba_m'] = round(cen.distance(calha))
        with open(os.path.join(GEO, nome), 'w', encoding='utf-8') as arq:
            if compacto:
                json.dump(g, arq, ensure_ascii=False, separators=(',', ':'))
            else:
                json.dump(g, arq, ensure_ascii=False, indent=1)
        print(f'[paraiba] dist_paraiba_m gravada em {nome} '
              f'({len(g["features"])} setores)')



# ---------------- 2. Risco hidro social por setor ----------------
ATRIBUTOS_CENSO = ('/home/hatch/workspace/censo2022-setores/processado/'
                   'setores_atributos.json')


def _soma_publicada(d):
    """Soma dos valores publicados (não nulos) de um dict por raça.
    Grupo com valor suprimido pelo IBGE fica fora do numerador e do
    denominador: a fração é calculada sobre os domicílios e pessoas
    cujos valores foram publicados, como declarado no método."""
    if not isinstance(d, dict):
        return None
    vals = [v for v in d.values() if v is not None]
    return sum(vals) if vals else None


def mesclar_atributos_censo():
    """Grava pct_esgoto_rede e taxa_analfabetismo_15mais em
    setores-2022.geojson a partir do processamento do Agregado por
    Setores (scripts/censo2022/processar_setores.py). Devolve o dict
    de atributos por setor para uso na mesma rodada."""
    if not os.path.exists(ATRIBUTOS_CENSO):
        print('[censo] atributos não encontrados; geojson existente é a fonte')
        return {}
    with open(ATRIBUTOS_CENSO, encoding='utf-8') as f:
        atributos = json.load(f)
    g = ler_geo('setores-2022.geojson')
    n_esg = n_alf = 0
    for feat in g['features']:
        p = feat['properties']
        v = atributos.get(p.get('setor')) or {}
        esg_num = _soma_publicada(v.get('dom_esgoto_rede'))
        resp_por_raca = v.get('dom_resp') or {}
        esg_den = _soma_publicada(resp_por_raca)
        pct_esg = None
        if esg_num is not None and esg_den:
            pct_esg = round(esg_num / esg_den, 4)
            n_esg += 1
        sabe = _soma_publicada(v.get('alfab_sabe'))
        nao_sabe = _soma_publicada(v.get('alfab_nao_sabe'))
        taxa_alf = None
        if sabe is not None and nao_sabe is not None and (sabe + nao_sabe) > 0:
            taxa_alf = round(nao_sabe / (sabe + nao_sabe), 4)
            n_alf += 1
        p['pct_esgoto_rede'] = pct_esg
        p['taxa_analfabetismo_15mais'] = taxa_alf
    with open(os.path.join(GEO, 'setores-2022.geojson'), 'w',
              encoding='utf-8') as arq:
        json.dump(g, arq, ensure_ascii=False, indent=1)
    print(f'[censo] pct_esgoto_rede em {n_esg} setores; '
          f'taxa_analfabetismo em {n_alf} setores')
    return atributos


def _pearson(x, y):
    n = len(x)
    mx = sum(x) / n
    my = sum(y) / n
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    dx = math.sqrt(sum((a - mx) ** 2 for a in x))
    dy = math.sqrt(sum((b - my) ** 2 for b in y))
    return num / (dx * dy) if dx > 0 and dy > 0 else 0.0


def _desvio(x):
    n = len(x)
    m = sum(x) / n
    return math.sqrt(sum((a - m) ** 2 for a in x) / n)


def pesos_critic(colunas):
    """Método CRITIC: C_j = sigma_j * soma_k(1 - r_jk); w_j = C_j/soma(C).
    Devolve (pesos, sigmas, correlacoes, entropias_shannon)."""
    k = len(colunas)
    sigmas = [_desvio(c) for c in colunas]
    corr = [[1.0 if i == j else _pearson(colunas[i], colunas[j])
             for j in range(k)] for i in range(k)]
    cs = [sigmas[j] * sum(1.0 - corr[j][m] for m in range(k) if m != j)
          for j in range(k)]
    soma = sum(cs)
    pesos = [c / soma for c in cs] if soma > 0 else [1.0 / k] * k
    _, entropias = pesos_entropia(colunas)
    return pesos, sigmas, corr, entropias


def risco_hidro_social():
    mesclar_atributos_censo()
    g = ler_geo('setores-2022.geojson')
    feats = g['features']
    rendas = [f['properties']['renda_mediana_resp'] for f in feats
              if f['properties'].get('renda_mediana_resp') is not None]
    rmin, rmax = min(rendas), max(rendas)
    linhas = []
    for f in feats:
        p = f['properties']
        fi = p.get('frac_inundacao_ig') or 0.0
        fe = p.get('frac_escorregamento_ig') or 0.0
        fm = p.get('frac_mancha_mottas_c1') or 0.0
        ameaca = 1.0 - (1.0 - fi) * (1.0 - fe) * (1.0 - fm)
        pessoas = p.get('pessoas') or 0.0
        renda = p.get('renda_mediana_resp')
        sub = []
        if renda is not None and rmax > rmin:
            sub.append((rmax - renda) / (rmax - rmin))
        if p.get('pct_esgoto_rede') is not None:
            sub.append(1.0 - p['pct_esgoto_rede'])
        if p.get('taxa_analfabetismo_15mais') is not None:
            sub.append(p['taxa_analfabetismo_15mais'])
        vuln = sum(sub) / 3.0 if len(sub) == 3 else None
        linhas.append({'setor': p.get('setor'), 'bairro_ibge': p.get('bairro_ibge'),
                       'pessoas': pessoas, 'ameaca': ameaca,
                       'pessoas_expostas_est': pessoas * ameaca,
                       'vuln': vuln, 'sub': sub, 'props': p})
    validos = [l for l in linhas if l['vuln'] is not None]
    exp_max = max((l['pessoas_expostas_est'] for l in validos), default=0.0)
    for l in validos:
        l['exposicao_norm'] = (l['pessoas_expostas_est'] / exp_max
                               if exp_max > 0 else 0.0)
    colunas = [[l['ameaca'] for l in validos],
               [l['exposicao_norm'] for l in validos],
               [l['vuln'] for l in validos]]
    pesos, sigmas, corr, entropias = pesos_critic(colunas)
    wA, wE, wV = pesos
    pesos_ent, _ = pesos_entropia(colunas)
    for l in validos:
        l['irhsu'] = wA * l['ameaca'] + wE * l['exposicao_norm'] + wV * l['vuln']
    classes = ['muito baixa', 'baixa', 'média', 'alta', 'muito alta']
    ordenados = sorted(validos, key=lambda l: l['irhsu'])
    n = len(ordenados)
    for i, l in enumerate(ordenados):
        l['classe'] = classes[min(4, int(5 * i / n))]
    por_classe = Counter(l['classe'] for l in validos)
    pessoas_classe = Counter()
    for l in validos:
        pessoas_classe[l['classe']] += l['pessoas']
    excluidos = [l for l in linhas if l['vuln'] is None]
    for l in linhas:
        l['props']['irhsu'] = (round(l['irhsu'], 4)
                               if l.get('irhsu') is not None else None)
        l['props']['irhsu_classe'] = l.get('classe')
    with open(os.path.join(GEO, 'setores-2022.geojson'), 'w',
              encoding='utf-8') as arq:
        json.dump(g, arq, ensure_ascii=False, indent=1)
    nomes = ['ameaca', 'exposicao', 'vulnerabilidade']
    saida = {
        'meta': {
            'fonte': 'Censo 2022 por setor (IBGE, malha definitiva, 251 setores) cruzado com risco IG de inundação e escorregamento (2012), mancha C1 dos Mottas (PSB 2022), renda mediana do responsável, esgoto em rede e alfabetização por setor (Censo 2022)',
            'periodo': 'Censo 2022; camadas de ameaça de 2012 (IG) e 2022 (Mottas)',
            'cobertura': f'{len(validos)} setores com índice de {len(linhas)}; {len(excluidos)} fora por falta de algum subcomponente de vulnerabilidade',
            'ressalvas': 'Índice relativo entre setores do próprio município, para priorização territorial. Não é probabilidade de dano, não é cota de inundação e não substitui vistoria nem alerta oficial.',
            'gerador': 'scripts/cruzamentos_v121.py'},
        'metodo': {
            'formula': 'IRHSU = wA*AMEACA + wE*EXPOSICAO + wV*VULNERABILIDADE',
            'componentes': {
                'AMEACA': 'fração da área do setor sob alguma camada de ameaça: 1 - (1-frac_inundacao_ig)*(1-frac_escorregamento_ig)*(1-frac_mancha_mottas_c1); união probabilística, aproximação declarada',
                'EXPOSICAO': 'pessoas do setor vezes AMEACA (interpolação areal, mesmo método do teste de racismo ambiental), normalizada pelo maior setor',
                'VULNERABILIDADE': 'média de três subcomponentes por setor: renda mediana do responsável invertida e normalizada entre a menor e a maior renda; fração de domicílios sem esgoto em rede (sobre os domicílios com valor publicado por raça do responsável); taxa de analfabetismo de 15 anos ou mais (sobre os valores publicados de sabe e não sabe ler e escrever)'},
            'pesos': {
                'metodo': 'CRITIC (Diakoulaki, Mavrotas e Papayannakis, 1995): C_j = sigma_j * soma_k(1 - r_jk) e w_j = C_j / soma(C_j); calculado dos próprios setores, nunca decretado',
                'wA_ameaca': round(wA, 4), 'wE_exposicao': round(wE, 4),
                'wV_vulnerabilidade': round(wV, 4),
                'desvios_padrao': {nomes[i]: round(sigmas[i], 4) for i in range(3)},
                'correlacoes': {'ameaca_exposicao': round(corr[0][1], 4),
                                'ameaca_vulnerabilidade': round(corr[0][2], 4),
                                'exposicao_vulnerabilidade': round(corr[1][2], 4)},
                'diagnostico_entropia_shannon': {
                    'entropias': {nomes[i]: round(entropias[i], 4) for i in range(3)},
                    'pesos_se_fosse_entropia': {nomes[i]: round(pesos_ent[i], 4) for i in range(3)},
                    'leitura': 'A entropia mede uniformidade das parcelas entre setores e quase anula a vulnerabilidade, que é comparativamente homogênea, embora varie em termos absolutos. O CRITIC foi adotado porque pondera contraste (desvio padrão) e não redundância entre componentes (1 menos correlação). Os dois cálculos ficam publicados para conferência.'}},
            'classes': 'quintis dos setores válidos (20% em cada classe); classe é posição relativa no município, não faixa absoluta de risco',
            'limitacoes': [
                'Exposição é interpolação areal: presume moradores uniformemente distribuídos no setor',
                'Ameaça combina camadas de anos e escalas diferentes (IG 2012 em 1:50.000 e mancha C1 de cenário hipotético de ruptura em dia seco)',
                'Fração sem esgoto e taxa de analfabetismo são calculadas sobre os valores publicados por raça; grupo com valor suprimido pelo IBGE fica fora do numerador e do denominador',
                'Setor sem algum subcomponente de vulnerabilidade fica fora do índice, nunca com valor presumido',
                'IPVS por setor não entra porque a SEADE não liberou o download nesta base (lacuna já declarada em data/censo-setores.json)']},
        'sintese': {
            'setores_validos': len(validos),
            'setores_fora': len(excluidos),
            'pessoas_fora': round(sum(l['pessoas'] for l in excluidos)),
            'pessoas_expostas_estimadas': round(sum(l['pessoas_expostas_est'] for l in linhas)),
            'setores_por_classe': {c: por_classe.get(c, 0) for c in classes},
            'pessoas_por_classe': {c: round(pessoas_classe.get(c, 0)) for c in classes}},
        'setores': [
            {'setor': l['setor'], 'bairro_ibge': l['bairro_ibge'],
             'pessoas': round(l['pessoas']),
             'ameaca': round(l['ameaca'], 4),
             'pessoas_expostas_est': round(l['pessoas_expostas_est']),
             'vulnerabilidade': (round(l['vuln'], 4) if l['vuln'] is not None else None),
             'irhsu': (round(l['irhsu'], 4) if l.get('irhsu') is not None else None),
             'classe': l.get('classe')}
            for l in sorted(linhas, key=lambda l: -(l.get('irhsu') or -1))]}
    with open(os.path.join(DATA, 'risco-hidro-social.json'), 'w',
              encoding='utf-8') as arq:
        json.dump(saida, arq, ensure_ascii=False, indent=1)
    print(f'[irhsu] válidos {len(validos)}, fora {len(excluidos)}; '
          f'pesos CRITIC A/E/V = {wA:.4f}/{wE:.4f}/{wV:.4f}; '
          f'expostas est. {saida["sintese"]["pessoas_expostas_estimadas"]}')
    return saida


# ---------------- 3. Prioridade de restauração de APP ----------------
def restauracao_prioridade():
    fontes = ler_data('fontes.json')
    acevp = fontes.get('acevp') or {}
    agreg = acevp.get('agregados') or {}
    chave = acevp.get('cruzamentos_chave') or {}

    def agg(dim, categoria):
        for item in agreg.get(dim, []):
            if item.get('categoria') == categoria:
                return item
        return {}

    app_total = agg('Dentro_app', 'Sim').get('area_ha')
    pot = {c: agg('Pot_joao', c).get('area_ha')
           for c in ('Muito alto', 'Alto', 'Médio', 'Baixo', 'Muito baixo')}
    bacia_prio = agg('Bacia_prio', 'Sim').get('area_ha')
    camada = ler_geo('potencial-restauracao-acevp.geojson')
    em_app = [f['properties'] for f in camada['features']
              if f['properties'].get('em_app') == 'Sim']
    camada_app_ha = round(sum(p.get('area_ha') or 0 for p in em_app), 1)
    camada_ma = round(sum(p.get('area_ha') or 0 for p in em_app
                          if p.get('potencial') == 'Muito alto'), 1)
    camada_a = round(sum(p.get('area_ha') or 0 for p in em_app
                         if p.get('potencial') == 'Alto'), 1)
    camada_pastagem = round(sum(p.get('area_ha') or 0 for p in em_app
                                if p.get('cobertura') == 'Pastagem'), 1)
    planos = ler_data('planos.json')
    macro = planos.get('macrodrenagem') or {}
    pontos = macro.get('pontos_criticos', [])
    com_bacia = Counter(x.get('bacia') for x in pontos if x.get('bacia'))
    bacias_plano = [{'nome': b.get('nome'), 'area_km2': b.get('area_km2'),
                     'curso_principal': b.get('curso_principal'),
                     'observacao': b.get('observacao'),
                     'pontos_criticos': com_bacia.get(b.get('nome'), 0)}
                    for b in macro.get('bacias', [])]
    floresta_app = chave.get('floresta_em_app_ha')
    pastagem_app = chave.get('pastagem_em_app_ha')
    saida = {
        'meta': {
            'fonte': 'ACEVP, Mapas do Vale 2026 (tabulações publicadas em data/fontes.json e atributos da camada potencial-restauracao-acevp); Plano de Macrodrenagem de Guaratinguetá (pontos críticos e bacias); PMMA (passivo de APP)',
            'periodo': 'ACEVP 2026 (cobertura 2024); plano de macrodrenagem e PMMA conforme documentos municipais',
            'cobertura': 'município inteiro, síntese municipal e por bacia nomeada; cruzamento espacial fino declarado impossível nesta versão, com motivo e rota',
            'ressalvas': 'Prioridade territorial de restauração, não obrigação por imóvel. Número de síntese municipal, sem promessa de efeito sobre ponto específico de alagamento.',
            'gerador': 'scripts/cruzamentos_v121.py'},
        'metodo': {
            'o_que_foi_calculado': 'Da tabulação completa da ACEVP (11.598 polígonos): APP total, APP em floresta e em pastagem, potencial de restauração por classe e área em bacia prioritária. Da camada de prioridade publicada nesta ferramenta (456 polígonos, recorte de potencial alto e muito alto): APP com potencial alto ou muito alto, por classe e por cobertura, somando o atributo area_ha da fonte. Do plano de macrodrenagem: pontos críticos por bacia nomeada.',
            'por_que_o_cruzamento_espacial_fino_ficou_fora': [
                'A geometria web da camada de prioridade foi simplificada para exibição: a área geométrica dos 101 polígonos em APP soma 23,9 ha, contra 6.132,5 ha do atributo area_ha da fonte, e nenhum polígono toca a camada de risco de inundação do IG na geometria simplificada. Cruzar essas geometrias geraria frações falsas.',
                'Os 34 pontos críticos do plano de macrodrenagem não têm coordenadas; o Atlas de Desastres também não tem geografia por evento (o registro é municipal). Sem ponto, não há como ligar recorrência a polígono.',
                'Só 11 dos 34 pontos casam com bairro da malha do IBGE pelo nome entre parênteses; nomes locais (Rocinha, Jardim Tamandaré) não são bairros na delimitação do IBGE, então um índice por bairro herdaria esse viés de nome.'],
            'rota_de_fechamento': 'Republicar a camada ACEVP a partir do shapefile integral (arquivo de 1 GB fora do repositório) com tolerância de simplificação que preserve área, e a Prefeitura georreferenciar os 34 pontos críticos do plano. Com os dois, o cruzamento polígono a ponto sai na versão seguinte.',
            'limitacoes': [
                'Pastagem em APP é o déficit principal mensurável; o passivo oficial do PMMA (4.804 a 6.205 ha, conforme o cenário do CAR) usa critério próprio e continua sendo a referência de obrigação',
                'Bacia prioritária da ACEVP é classe da fonte, não medição desta ferramenta',
                'Ponto crítico sem bacia nomeada (20 de 34) não entra na contagem por bacia']},
        'sintese': {
            'app_total_ha': app_total,
            'app_em_floresta_ha': floresta_app,
            'app_em_pastagem_ha': pastagem_app,
            'app_potencial_muito_alto_ha': camada_ma,
            'app_potencial_alto_ha': camada_a,
            'app_potencial_alto_ou_muito_alto_ha': camada_app_ha,
            'app_prioritaria_em_pastagem_ha': camada_pastagem,
            'potencial_municipio_muito_alto_ha': pot.get('Muito alto'),
            'potencial_municipio_alto_ha': pot.get('Alto'),
            'bacia_prioritaria_acevp_ha': bacia_prio,
            'pmma_passivo_app_ha': [4804, 6205],
            'pontos_criticos_plano': len(pontos),
            'pontos_com_bacia_nomeada': int(sum(com_bacia.values())),
            'pontos_por_bacia': dict(com_bacia)},
        'bacias_plano_macrodrenagem': bacias_plano}
    with open(os.path.join(DATA, 'restauracao-prioridade.json'), 'w',
              encoding='utf-8') as arq:
        json.dump(saida, arq, ensure_ascii=False, indent=1)
    print(f'[restauracao] APP total {app_total} ha; camada prioritária '
          f'{camada_app_ha} ha (MA {camada_ma}, A {camada_a}); '
          f'pontos por bacia {dict(com_bacia)}')
    return saida


if __name__ == '__main__':
    distancia_paraiba()
    risco_hidro_social()
    restauracao_prioridade()
    print('cruzamentos_v121 concluído')
