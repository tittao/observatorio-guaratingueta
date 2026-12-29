#!/usr/bin/env python3
"""Gera data/fontes.json e camadas simplificadas em data/geografia/ a partir
das fontes capturadas em ~/workspace/user/clima/alertas/fontes/ (DataGEO SP,
Entradas: capturas locais datadas. Saídas: data/fontes.json e camadas.
Roda à mão quando uma fonte estática é recapturada; não é coletor.
ACEVP/Mapas do Vale, SAEG, CNUC, IBGE FCU, ANA ottobacias/SNIRH, CETESB,
Plano Diretor 2019, Restauração UGRHI 02). Somente biblioteca padrão.

Uso: python3 scripts/gerar_fontes.py [--data AAAA-MM-DD] [--pular-acevp-geo]
A camada de potencial ACEVP lê o shapefile de 2 GB dentro do zip em fluxo
(sem descompactar); --pular-acevp-geo mantém a camada já gerada.
Também regenera data/catalogo.json a partir do alertas.db, se ele existir.
Vazio nunca vira zero: campo ausente sai como null.
"""
import argparse, csv, json, math, os, re, sqlite3, statistics, struct, sys, unicodedata, zipfile
from collections import Counter, defaultdict
from datetime import date

csv.field_size_limit(10 ** 9)
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTES = os.path.expanduser('~/workspace/user/clima/alertas/fontes')
BANCO = os.path.expanduser('~/workspace/user/clima/alertas/alertas.db')
GEO = os.path.join(RAIZ, 'data', 'geografia')
VERSAO = 'v1.11 Beta'  # carimbo da ferramenta (= comum.VERSAO; manter igual)


def ler_csv(caminho):
    with open(caminho, encoding='utf-8', errors='replace', newline='') as f:
        return list(csv.DictReader(f))


def num(v):
    try:
        return float(str(v).replace(',', '.'))
    except (TypeError, ValueError):
        return None


def meta(fonte, periodo, cobertura, ressalvas=''):
    return {'fonte': fonte, 'periodo': periodo, 'cobertura': cobertura, 'ressalvas': ressalvas}


# ---------- geometria (biblioteca padrão) ----------
def dp(pontos, tol):
    """Douglas-Peucker iterativo sobre lista de (x, y)."""
    if len(pontos) <= 2:
        return pontos
    manter = [False] * len(pontos)
    manter[0] = manter[-1] = True
    pilha = [(0, len(pontos) - 1)]
    while pilha:
        i, j = pilha.pop()
        if j <= i + 1:
            continue
        x1, y1 = pontos[i]; x2, y2 = pontos[j]
        dx, dy = x2 - x1, y2 - y1
        norma = math.hypot(dx, dy) or 1e-12
        pior, dmax = None, tol
        for k in range(i + 1, j):
            d = abs(dy * pontos[k][0] - dx * pontos[k][1] + x2 * y1 - y2 * x1) / norma
            if d > dmax:
                dmax, pior = d, k
        if pior is not None:
            manter[pior] = True
            pilha += [(i, pior), (pior, j)]
    return [p for p, m in zip(pontos, manter) if m]


def dp_anel(pontos, tol):
    """Simplifica anel fechado dividindo no ponto mais distante do primeiro."""
    bruto = [tuple(p[:2]) for p in pontos]
    if len(bruto) > 1 and bruto[0] == bruto[-1]:
        bruto = bruto[:-1]
    if len(bruto) < 4:
        return bruto + [bruto[0]] if bruto else []
    longe = max(range(len(bruto)),
                key=lambda i: (bruto[i][0] - bruto[0][0]) ** 2 + (bruto[i][1] - bruto[0][1]) ** 2)
    cadeia1 = dp(bruto[:longe + 1], tol)
    cadeia2 = dp(bruto[longe:] + [bruto[0]], tol)
    return cadeia1[:-1] + cadeia2


def simplificar_geom(geom, tol):
    if not geom:
        return None
    tipo, coords = geom['type'], geom['coordinates']
    def anel(a):
        pts = dp_anel(a, tol)
        if len(pts) < 4:
            return None
        if pts[0] != pts[-1]:
            pts.append(pts[0])
        return [[round(x, 5), round(y, 5)] for x, y in pts]
    def poligono(p):
        aneis = [anel(a) for a in p]
        aneis = [a for a in aneis if a]
        return aneis or None
    if tipo == 'Polygon':
        p = poligono(coords)
        return {'type': 'Polygon', 'coordinates': p} if p else None
    if tipo == 'MultiPolygon':
        ps = [poligono(p) for p in coords]
        ps = [p for p in ps if p]
        return {'type': 'MultiPolygon', 'coordinates': ps} if ps else None
    if tipo == 'Point':
        return {'type': 'Point', 'coordinates': [round(coords[0], 5), round(coords[1], 5)]}
    return geom


def aneis_externos(geom):
    if not geom:
        return []
    if geom['type'] == 'Polygon':
        return [geom['coordinates'][0]]
    if geom['type'] == 'MultiPolygon':
        return [p[0] for p in geom['coordinates']]
    return []


def centroide(geom):
    aneis = aneis_externos(geom)
    if not aneis:
        return None
    anel = max(aneis, key=len)
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(anel, anel[1:]):
        cruz = x1 * y2 - x2 * y1
        a += cruz; cx += (x1 + x2) * cruz; cy += (y1 + y2) * cruz
    if abs(a) < 1e-15:
        return [sum(p[0] for p in anel) / len(anel), sum(p[1] for p in anel) / len(anel)]
    return [cx / (3 * a), cy / (3 * a)]


def dentro(ponto, anel):
    x, y = ponto; dentro_ = False
    for (x1, y1), (x2, y2) in zip(anel, anel[1:]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            dentro_ = not dentro_
    return dentro_


class IndicePoligonos:
    """Ponto-em-polígono com pré-filtro por caixa envolvente."""
    def __init__(self, feicoes):
        self.itens = []
        for f in feicoes:
            for anel in aneis_externos(f.get('geometry')):
                xs = [p[0] for p in anel]; ys = [p[1] for p in anel]
                self.itens.append((min(xs), min(ys), max(xs), max(ys), anel, f['properties']))
    def buscar(self, ponto):
        if not ponto:
            return None
        x, y = ponto
        for x0, y0, x1, y1, anel, props in self.itens:
            if x0 <= x <= x1 and y0 <= y <= y1 and dentro(ponto, anel):
                return props
        return None


def gravar_geo(nome, feicoes):
    obj = {'type': 'FeatureCollection', 'features': feicoes}
    texto = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(GEO, nome), 'w', encoding='utf-8') as f:
        f.write(texto)
    print(f'  {nome}: {len(feicoes)} feições, {len(texto)/1024:.0f} KB')
    return len(feicoes)


def camada_de_arquivo(origem, destino, tol, props_fn, filtro=None):
    with open(origem, encoding='utf-8') as f:
        dados = json.load(f)
    saida = []
    for feat in dados.get('features', []):
        if filtro and not filtro(feat):
            continue
        g = simplificar_geom(feat.get('geometry'), tol) or simplificar_geom(feat.get('geometry'), tol / 20)
        if g:
            saida.append({'type': 'Feature', 'properties': props_fn(feat['properties']), 'geometry': g})
    gravar_geo(destino, saida)
    return saida


def parse_wkt_multipoligono(wkt):
    """MULTIPOLYGON (((x y, ...)), ...) -> geometria GeoJSON."""
    poligonos = []
    for bloco in re.findall(r'\(\((.*?)\)\)', wkt, re.S):
        aneis = []
        for anel_txt in re.findall(r'\(([^()]*)\)', bloco):
            pts = []
            for par in anel_txt.split(','):
                xy = par.strip().split()
                if len(xy) >= 2:
                    pts.append([float(xy[0]), float(xy[1])])
            if len(pts) >= 4:
                aneis.append(pts)
        if aneis:
            poligonos.append(aneis)
    if not poligonos:  # POLYGON simples
        aneis = []
        for anel_txt in re.findall(r'\(([^()]*)\)', wkt):
            pts = [[float(p.split()[0]), float(p.split()[1])]
                   for p in anel_txt.split(',') if len(p.split()) >= 2]
            if len(pts) >= 4:
                aneis.append(pts)
        if aneis:
            poligonos = [aneis]
    return {'type': 'MultiPolygon', 'coordinates': poligonos} if poligonos else None


# UTM 23S (SIRGAS 2000 / GRS80) -> lat/lon, fórmula inversa da projeção
def utm23s_para_latlon(x, y):
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f); ep2 = e2 / (1 - e2); k0 = 0.9996
    lon0 = math.radians(-45.0)
    m = (y - 10000000.0) / k0
    mu = m / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    fp = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
          + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
          + (151 * e1 ** 3 / 96) * math.sin(6 * mu))
    sen, cos, tan = math.sin(fp), math.cos(fp), math.tan(fp)
    n1 = a / math.sqrt(1 - e2 * sen ** 2)
    r1 = a * (1 - e2) / (1 - e2 * sen ** 2) ** 1.5
    t1 = tan ** 2; c1 = ep2 * cos ** 2
    d = (x - 500000.0) / (n1 * k0)
    lat = fp - (n1 * tan / r1) * (d ** 2 / 2
          - (5 + 3 * t1 + 10 * c1 - 4 * c1 ** 2 - 9 * ep2) * d ** 4 / 24
          + (61 + 90 * t1 + 298 * c1 + 45 * t1 ** 2 - 252 * ep2 - 3 * c1 ** 2) * d ** 6 / 720)
    lon = lon0 + (d - (1 + 2 * t1 + c1) * d ** 3 / 6
          + (5 - 2 * c1 + 28 * t1 - 8 * ep2 + 8 * c1 ** 2 + 24 * t1 ** 2) * d ** 5 / 120) / cos
    return [round(math.degrees(lon), 5), round(math.degrees(lat), 5)]


def sem_acento(s):
    return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().upper().strip()


def camada_acevp():
    """Potencial de restauração alto/muito alto em Guaratinguetá, lendo o
    shapefile ACEVP (2 GB) dentro do zip em fluxo, registro a registro."""
    caminho = os.path.join(FONTES, 'acevp', 'Shapefile_Mapas_do_vale_2026.zip')
    if not os.path.exists(caminho):
        print('  ACEVP: zip ausente, camada não gerada'); return
    feicoes = []
    with zipfile.ZipFile(caminho) as z:
        dbf = z.open('Mapas_do_vale_2026.dbf')
        cab = dbf.read(32)
        n, headerlen, reclen = struct.unpack('<IHH', cab[4:12])
        resto = dbf.read(headerlen - 32)
        campos, pos = [], 1
        for off in range(0, len(resto) - 1, 32):
            if resto[off] == 0x0D:
                break
            nome = resto[off:off + 11].split(b'\0')[0].decode('utf-8', 'replace')
            ln = resto[off + 16]
            campos.append((nome, pos, ln)); pos += ln
        idx = {nome: (p, ln) for nome, p, ln in campos}
        shp = z.open('Mapas_do_vale_2026.shp')
        shp.read(100)
        def campo(rec, nome):
            p, ln = idx[nome]
            return rec[p:p + ln].decode('utf-8', 'replace').strip()
        for _ in range(n):
            rec = dbf.read(reclen)
            cab_shp = shp.read(8)
            if len(cab_shp) < 8:
                break
            conteudo_len = struct.unpack('>i', cab_shp[4:8])[0] * 2
            conteudo = shp.read(conteudo_len)
            if sem_acento(campo(rec, 'Municipio')) != 'GUARATINGUETA':
                continue
            pot = campo(rec, 'Pot_joao')
            if pot not in ('Muito alto', 'Alto') or (num(campo(rec, 'Área')) or 0) < 5:
                continue  # camada de visualização: só polígonos de 5 ha ou mais
            if len(conteudo) < 44 or struct.unpack('<i', conteudo[:4])[0] != 5:
                continue
            nparts, npoints = struct.unpack('<ii', conteudo[36:44])
            partes = struct.unpack(f'<{nparts}i', conteudo[44:44 + 4 * nparts])
            base = 44 + 4 * nparts
            pts = [struct.unpack_from('<dd', conteudo, base + 16 * i) for i in range(npoints)]
            aneis = []
            for i, ini in enumerate(partes):
                fim = partes[i + 1] if i + 1 < nparts else npoints
                bruto = pts[ini:fim]
                area_m2 = abs(sum(x1 * y2 - x2 * y1
                                  for (x1, y1), (x2, y2) in zip(bruto, bruto[1:] + bruto[:1]))) / 2
                if area_m2 < 500:
                    continue  # fragmento menor que 0,2 ha: fora da camada de visualização
                anel = dp_anel(bruto, 800.0)  # simplifica em metros (UTM)
                if len(anel) >= 4:
                    if anel[0] != anel[-1]:
                        anel.append(anel[0])
                    aneis.append([utm23s_para_latlon(x, y) for x, y in anel])
            if aneis:
                feicoes.append({'type': 'Feature', 'properties': {
                    'nome': f'Potencial de restauração {pot.lower()}',
                    'potencial': pot, 'cobertura': campo(rec, 'Descricao'),
                    'em_app': campo(rec, 'Dentro_app'), 'em_reserva_legal': campo(rec, 'DentroRL'),
                    'area_ha': num(campo(rec, 'Área'))},
                    'geometry': {'type': 'MultiPolygon', 'coordinates': [[a] for a in aneis]}})
    gravar_geo('potencial-restauracao-acevp.geojson', feicoes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=date.today().isoformat())
    ap.add_argument('--pular-acevp-geo', action='store_true')
    args = ap.parse_args()
    os.makedirs(GEO, exist_ok=True)
    F = FONTES
    saida = {'versao': VERSAO, 'gerado_em': args.data}

    # --- Unidades de conservação (CNUC) ---
    nomes_uc = {'0000.00.1521': 'APA Mananciais do Rio Paraíba do Sul',
                '0000.00.0011': 'APA Serra da Mantiqueira',
                '0000.35.2875': 'RPPN Sítio Manacá'}
    ucs = []
    for r in ler_csv(os.path.join(F, 'geoamb_unidades_conservacao.csv')):
        ucs.append({'codigo_cnuc': r['cd_cnuc'],
                    'nome': nomes_uc.get(r['cd_cnuc'], r['nome_uc'].title()),
                    'esfera': r['esfera'], 'categoria': r['categoria'],
                    'ato_criacao': r['ato_criacao'], 'ano_criacao': int(r['ano_criacao']),
                    'orgao_gestor': r['orgao_gestor'].title(),
                    'ha_no_municipio': num(r['ha_no_municipio_calc']),
                    'pct_municipio': num(r['pct_municipio_calc']),
                    'plano_manejo': r['plano_manejo'], 'conselho_gestor': r['conselho_gestor']})
    total_apa = sum(u['ha_no_municipio'] for u in ucs if u['categoria'] == 'Área de Proteção Ambiental')
    saida['unidades_conservacao'] = {
        'meta': meta('CNUC/MMA (cadastro 2026_07; polígonos 2025_08), área no município por interseção com a malha municipal',
                     'cadastro de jul/2026', '3 unidades que abrangem Guaratinguetá',
                     'APA é unidade de uso sustentável: não é parque fechado; moradia, agricultura e cidade continuam existindo dentro dela, com regras próprias.'),
        'lista': ucs, 'total_apa_ha': round(total_apa, 1),
        'pct_municipio_em_apa': round(sum(u['pct_municipio'] for u in ucs
                                          if u['categoria'] == 'Área de Proteção Ambiental'), 2)}

    # --- FCU Eufrásio Fernandes (IBGE 2022) ---
    r = ler_csv(os.path.join(F, 'geoamb_favelas_ibge_2022.csv'))[0]
    saida['fcu'] = {'meta': meta('IBGE, Favelas e Comunidades Urbanas do Censo 2022 (WFS + SIDRA 9883/9887)',
                                 'Censo 2022', '1 comunidade no município'),
                    'nome': r['nm_fcu'], 'codigo': r['cd_fcu'],
                    'populacao': int(r['populacao_2022']),
                    'domicilios_total': int(r['domicilios_total_2022']),
                    'domicilios_particulares_ocupados': int(r['domicilios_part_perm_ocupados_2022']),
                    'domicilios_improvisados': int(r['domicilios_improvisados_2022']),
                    'area_ha': num(r['area_ha_calc']),
                    'centroide': [num(r['centroide_lat']), num(r['centroide_lon'])],
                    'setores_associados': r['setores_associados'].split(';')}

    # --- Ottobacias ANA ---
    otto = ler_csv(os.path.join(F, 'geoamb_ottobacias_ana.csv'))
    def agrupa(chave):
        soma = defaultdict(float); cont = Counter()
        for o in otto:
            soma[o[chave]] += num(o['area_no_municipio_km2']) or 0; cont[o[chave]] += 1
        return [{'codigo': k, 'area_km2': round(v, 2), 'ottobacias': cont[k]}
                for k, v in sorted(soma.items(), key=lambda kv: -kv[1])]
    cursos = defaultdict(float)
    for o in otto:
        cursos[o['cocursodag']] += num(o['area_no_municipio_km2']) or 0
    saida['ottobacias'] = {
        'meta': meta('ANA/SNIRH, Base Hidrográfica Ottocodificada do Paraíba do Sul (versão 2017-04-03), recorte por interseção com a malha municipal',
                     'base de 2017', f"{len(otto)} ottobacias no município",
                     'Ottobacia é o pedaço de terra que drena para um trecho de rio. Nível 5 é a bacia maior; nível 6, a subdivisão dela.'),
        'total': len(otto), 'area_km2': round(sum(num(o['area_no_municipio_km2']) or 0 for o in otto), 2),
        'ordem_maxima': max(int(o['nuordemcda']) for o in otto),
        'nivel5': agrupa('nunivotto5'), 'nivel6': agrupa('nunivotto6')[:12],
        'maiores_cursos': [{'codigo': k, 'area_km2': round(v, 2)}
                           for k, v in sorted(cursos.items(), key=lambda kv: -kv[1])[:8]]}

    # --- Qualidade da água CETESB ---
    pontos = [{'ponto': r['ponto'], 'rio': r['rio'], 'municipio': r['municipio'],
               'lat': num(r['lat']), 'lon': num(r['lon']), 'obs': r['obs']}
              for r in ler_csv(os.path.join(F, 'geoamb_qualidade_agua_cetesb_pontos.csv'))]
    series = defaultdict(lambda: defaultdict(list))
    for r in ler_csv(os.path.join(F, 'geoamb_qualidade_agua_cetesb_indices.csv')):
        series[r['ponto']][r['indice']].append([int(r['ano']), num(r['valor'])])
    iqa_recente = [{'ano': int(r['ano']), 'ponto': r['codigo'], 'corpo_dagua': r['corpo_dagua'],
                    'local': r['local'], 'iqa': num(r['valor_iqa']), 'classe': r['classe'],
                    'lat': num(r['lat']), 'lon': num(r['lon'])}
                   for r in ler_csv(os.path.join(F, 'datageo-sp', 'iqa_cetesb_2024_2025_bbox.csv'))]
    saida['qualidade_cetesb'] = {
        'meta': meta('CETESB, Apêndice M (médias anuais 2018–2023) e DataGEO SP (IQA 2024–2025)',
                     '2018–2025', '4 pontos: 1 no município (captação) e 3 no Paraíba vizinho',
                     'Não há ponto CETESB no rio Paraíba dentro de Guaratinguetá. IQA resume a qualidade geral; IAP é o índice voltado à água para abastecimento. Em 2024, o IAP da captação foi péssimo no período chuvoso (out–mar) e bom na estiagem (CETESB, Apêndice D UGRHI 2).'),
        'pontos': pontos,
        'series': {p: {i: sorted(v) for i, v in inds.items()} for p, inds in series.items()},
        'iqa_2024_2025': sorted(iqa_recente, key=lambda x: (x['ponto'], x['ano']))}

    # --- SAEG: qualidade mensal + prazos ---
    linhas = ler_csv(os.path.join(F, 'saeg-carta-servicos', 'qualidade_agua_mensal_2025_2026.csv'))
    meses = {}
    for r in linhas:
        meses.setdefault((int(r['ano']), int(r['mes'])), []).append(r)
    qualidade_mensal = []
    for (ano, mes), sub in sorted(meses.items()):
        item = {'ano': ano, 'mes': mes, 'sistemas': len(sub),
                'coliformes_totais_ausencia': sum(1 for r in sub if r['coli_total'] == 'Ausência'),
                'coliformes_fecais_ausencia': sum(1 for r in sub if r['coli_fecal'] == 'Ausência')}
        for campo in ('cloro', 'ph', 'cor', 'fluoreto', 'aluminio', 'ferro'):
            vals = [num(r[campo]) for r in sub]
            vals = [v for v in vals if v is not None]
            item[campo] = ({'min': round(min(vals), 2), 'mediana': round(statistics.median(vals), 2),
                            'max': round(max(vals), 2)} if vals else None)
        qualidade_mensal.append(item)
    servicos = [{'servico': r['servico'], 'prazo': r['prazo_mencionado'] or None, 'url': r['url']}
                for r in ler_csv(os.path.join(F, 'saeg-carta-servicos', 'servicos.csv'))]
    saida['saeg'] = {
        'meta': meta('SAEG, relatórios mensais de qualidade da água distribuída e Carta de Serviços; tarifa pela Deliberação ARSESP nº 1.773/2026',
                     'jan/2025–dez/2026 (sem nov/2025 na listagem)', f"{len(linhas)} linhas, 33–38 sistemas por mês",
                     'É a água já tratada, na rede: não confundir com a qualidade do rio na captação (CETESB). Ausência de coliformes é o resultado esperado; presença exigiria ação da companhia.'),
        'qualidade_mensal': qualidade_mensal, 'servicos': servicos,
        'tarifa': 'Deliberação ARSESP nº 1.773, de 11/02/2026 (reajuste de tarifas de água e esgoto da SAEG)'}

    # --- ACEVP / Mapas do Vale ---
    agregados = defaultdict(list)
    for r in ler_csv(os.path.join(F, 'acevp', 'mapas_do_vale_2026_guaratingueta_agregados.csv')):
        agregados[r['dimensao']].append({'categoria': r['categoria'],
                                         'poligonos': int(r['poligonos']),
                                         'area_ha': round(num(r['area_campo_area']), 1)})
    cruz = {}
    for r in ler_csv(os.path.join(F, 'acevp', 'mapas_do_vale_2026_guaratingueta_cruzamentos.csv')):
        cruz[(r['dimensao1'], r['valor1'], r['dimensao2'], r['valor2'])] = round(num(r['area_ha']), 1)
    with open(os.path.join(F, 'acevp', 'numeros_publicos_site.json'), encoding='utf-8') as f:
        numeros_publicos = json.load(f)
    saida['acevp'] = {
        'meta': meta('ACEVP, Mapas do Vale 2026 (interseção MapBiomas Coleção 10/2024, APP, Reserva Legal, CAR, UCs e potencial de restauração), recorte de Guaratinguetá',
                     'base 2026 (cobertura 2024)', '11.598 polígonos, 75.302 ha somados',
                     'Áreas da interseção publicada pela ACEVP, não o passivo oficial do SICAR. Potencial de restauração é modelo de priorização, não obrigação legal de cada imóvel.'),
        'agregados': dict(agregados),
        'cruzamentos_chave': {
            'pastagem_em_app_ha': cruz.get(('Dentro_app', 'Sim', 'Descricao', 'Pastagem')),
            'floresta_em_app_ha': cruz.get(('Dentro_app', 'Sim', 'Descricao', 'Formação Florestal')),
            'floresta_em_reserva_legal_ha': cruz.get(('DentroRL', 'Sim', 'Descricao', 'Formação Florestal')),
            'pastagem_em_reserva_legal_ha': cruz.get(('DentroRL', 'Sim', 'Descricao', 'Pastagem'))},
        'numeros_publicos': numeros_publicos}

    # --- Inventário Florestal 2020 + risco IG + restauração ---
    inv = ler_csv(os.path.join(F, 'datageo-sp', 'inventario_florestal_2020_guaratingueta.csv'))
    por_fito = defaultdict(lambda: [0, 0.0])
    for r in inv:
        por_fito[r['FITOFISIO']][0] += 1
        por_fito[r['FITOFISIO']][1] += num(r['AREA']) or 0
    saida['inventario_florestal'] = {
        'meta': meta('Inventário Florestal do Estado de São Paulo 2020 (IPA), via DataGEO SP, só Guaratinguetá',
                     '2020', f"{len(inv)} polígonos de vegetação natural",
                     'Conta remanescente de vegetação natural mapeado em detalhe; por isso é maior que a floresta do MapBiomas, que classifica imagem de satélite em classes mais grossas.'),
        'poligonos': len(inv), 'area_ha': round(sum(num(r['AREA']) or 0 for r in inv), 1),
        'por_fitofisionomia': [{'tipo': k, 'poligonos': v[0], 'area_ha': round(v[1], 1)}
                               for k, v in sorted(por_fito.items(), key=lambda kv: -kv[1][1])]}

    def contagem_risco(arquivo):
        with open(os.path.join(F, 'datageo-sp', arquivo), encoding='utf-8') as f:
            feats = json.load(f)['features']
        return len(feats), dict(Counter((x['properties'].get('Risco') or '').strip() for x in feats))
    n_inund, risco_inund = contagem_risco('risco_inundacao_ig_guaratingueta.geojson')
    n_esc, risco_esc = contagem_risco('risco_escorregamento_ig_guaratingueta.geojson')
    saida['risco_ig'] = {
        'meta': meta('Instituto Geológico (IG), áreas de risco mapeadas em 2012 (publicação 2014), via DataGEO SP, só Guaratinguetá',
                     'mapeamento de 2012', f'{n_inund} polígonos de inundação e {n_esc} de escorregamento',
                     'Mapeamento antigo e pontual: mostra onde o risco foi reconhecido em campo na época, não é mancha atual de inundação. O SGB/CPRM não tem setorização de risco publicada para Guaratinguetá (consulta de 24/12/2026: 0 setores).'),
        'inundacao': {'poligonos': n_inund, 'por_risco': risco_inund},
        'escorregamento': {'poligonos': n_esc, 'por_risco': risco_esc}}

    with open(os.path.join(F, 'datageo-sp', 'areas_prioritarias_restauracao_paraiba_sul_sma_2018_pol.geojson'),
              encoding='utf-8') as f:
        prio = json.load(f)['features']
    saida['restauracao'] = {
        'meta': meta('Plano Diretor de Restauração Florestal da UGRHI 02 (CBH-PS/Iniciativa Verde/WRI Brasil); ROAM Vale do Paraíba 2018; áreas prioritárias SMA 2018 e Programa Nascentes SEMIL 02/2024 via DataGEO SP',
                     '2018–2024', 'déficit municipal de Reserva Legal e áreas prioritárias na caixa do município',
                     'Déficit de Reserva Legal é estimativa do plano regional a partir do CAR, não autuação individual. Áreas prioritárias SMA 2018 vêm recortadas pela caixa do município e incluem bordas de vizinhos; no mapa, só entram as com centro dentro do limite municipal.'),
        'deficit_reserva_legal_ha': 998.21,
        'deficit_posicao_ugrhi': '3º maior da UGRHI 02, atrás de Pindamonhangaba (1.879 ha) e São José dos Campos (1.703 ha)',
        'areas_prioritarias_sma2018': {'poligonos_na_caixa': len(prio),
            'por_prioridade': dict(Counter(x['properties'].get('prioridade') for x in prio))},
        'programa_nascentes_semil_2024': {'classe_prioridade_municipio': 'Muito Alta',
                                          'percentual_vegetacao_natural': 33},
        'microbacias_prioritarias_roam': ['Córrego das Posses', 'Ribeirão dos Lemes', 'Ribeirão Gomeral',
                                          'Rio Guaratinguetá', 'Córrego Invernada']}

    # --- Estações SNIRH ---
    estacoes = []
    for r in ler_csv(os.path.join(F, 'geoamb_estacoes_hidrometricas_inventario.csv')):
        estacoes.append({'codigo': r['codigo'], 'nome': r['nome'].title(), 'tipos': r['tipos'],
                         'lat': num(r['lat']), 'lon': num(r['lon']),
                         'area_drenagem_km2': num(r['area_drenagem_km2']),
                         'ja_no_banco': r['ja_no_banco'] == '1',
                         'ultima_atualizacao_camada': r['ultima_atualizacao_camada']})
    calha_cod = ['58183000', '58204000', '58218000', '58235100']
    saida['estacoes_snirh'] = {
        'meta': meta('ANA/SNIRH, Rede Hidrometeorológica Nacional (camada do inventário, registros atualizados até ~2014/2015)',
                     'inventário consultado em dez/2026', f"{len(estacoes)} estações na caixa da região, 31 novas além das 8 já usadas",
                     'As séries históricas das estações novas ainda não foram baixadas: aqui é inventário, não medição. A camada do SNIRH está desatualizada e não traz, por exemplo, a estação do Piagui (58212150) já usada nesta ferramenta.'),
        'lista': estacoes,
        'calha_paraiba': [next(e for e in estacoes if e['codigo'] == c) for c in calha_cod],
        'series_baixadas': False}

    # --- Linha de base 2019 (esgoto etc.) ---
    saida['linha_base_2019'] = {
        'meta': meta('Diagnóstico da revisão do Plano Diretor Municipal (Produto 4, 2019), dados de 2016–2019',
                     '2016–2019', 'linha de base municipal pré-PDE 2022',
                     'Retrato antigo para comparação histórica, não situação atual do saneamento.'),
        'coleta_esgoto_urbana_pct': 92, 'coleta_esgoto_snis_2016_pct': 88.34,
        'tratamento_esgoto_snis_2016_pct': 21.61, 'atendimento_agua_pct_aprox': 100,
        'vegetacao_natural_ha': 15313, 'precipitacao_media_anual_mm': 1312.0,
        'temperatura_media_anual_c': 21.9}

    # --- Tamandaré fev/2024 a partir dos snapshots existentes ---
    def snapshot(nome):
        with open(os.path.join(RAIZ, 'data', nome + '.json'), encoding='utf-8') as f:
            return json.load(f)
    chuva, cem, rios = snapshot('chuva'), snapshot('cemaden'), snapshot('rios')
    fev = [x for x in chuva['serie_diaria'] if x[0].startswith('2024-02') and x[1] is not None]
    janela = [x for x in chuva['serie_diaria'] if '2024-02-15' <= x[0] <= '2024-02-29' and x[1] is not None]
    par_fev = [x for x in rios['paraiba']['serie'] if x[0].startswith('2024-02') and x[2] is not None]
    cem_fev = {}
    for nome, e in cem['estacoes'].items():
        dias = [x for x in e['serie_diaria'] if x[0].startswith('2024-02')]
        cem_fev[nome] = {'total_mm': round(sum(x[1] or 0 for x in dias), 1), 'dias': len(dias),
                         'maior_dia': max(dias, key=lambda x: x[1] or 0)[:2] if dias else None}
    saida['tamandare_fev2024'] = {
        'meta': meta('PLANCON Jardim Tamandaré (2025, p.4) para o evento; chuva ANA 58204000 e CEMADEN; vazão ANA 58204000',
                     'fevereiro de 2024', 'mês completo na ANA (29 dias com leitura)',
                     'O plano registra o mês da última inundação, sem o dia exato; por isso mostramos o mês e a janela de maior chuva, sem afirmar o dia do evento.'),
        'evento': 'Última inundação do Jardim Tamandaré: fevereiro de 2024, mais de 200 casas atingidas e 60 pessoas resgatadas de bote (PLANCON, p.4).',
        'chuva_fev2024_mm': round(sum(x[1] for x in fev), 1),
        'normal_fev_mm': next(m['normal_mm'] for m in chuva['meses'] if m['ano'] == 2024 and m['mes'] == 2),
        'maior_dia': max(fev, key=lambda x: x[1]),
        'segundo_maior_dia': sorted(fev, key=lambda x: -x[1])[1],
        'chuva_15a29_fev_mm': round(sum(x[1] for x in janela), 1),
        'paraiba_maior_vazao_fev': max(par_fev, key=lambda x: x[2]),
        'cemaden_fev2024': cem_fev}

    # ---------- camadas geográficas ----------
    print('Camadas:')
    with open(os.path.join(GEO, 'limite.geojson'), encoding='utf-8') as f:
        limite = json.load(f)['features']
    idx_limite = IndicePoligonos(limite)

    # Remanescentes do Inventário Florestal (WKT)
    feats = []
    for r in inv:
        if (num(r['AREA']) or 0) < 0.1:
            continue  # camada de visualização: remanescentes de 0,1 ha ou mais
        g = simplificar_geom(parse_wkt_multipoligono(r['the_geom']), 0.0005)
        if g:
            feats.append({'type': 'Feature', 'properties': {
                'nome': r['FITOFISIO'], 'sigla': r['SIGLA'], 'area_ha': round(num(r['AREA']), 1)},
                'geometry': g})
    gravar_geo('remanescentes-inventario-2020.geojson', feats)

    camada_de_arquivo(os.path.join(F, 'datageo-sp', 'risco_inundacao_ig_guaratingueta.geojson'),
                      'risco-ig-inundacao.geojson', 0.0004,
                      lambda p: {'nome': 'Área de risco de inundação (IG)', 'risco': (p.get('Risco') or '').strip(),
                                 'ano_mapeamento': (p.get('Ano') or '').strip()})
    camada_de_arquivo(os.path.join(F, 'datageo-sp', 'risco_escorregamento_ig_guaratingueta.geojson'),
                      'risco-ig-escorregamento.geojson', 0.0004,
                      lambda p: {'nome': 'Área de risco de escorregamento (IG)', 'risco': (p.get('Risco') or '').strip(),
                                 'ano_mapeamento': (p.get('Ano') or '').strip()})
    camada_de_arquivo(os.path.join(F, 'datageo-sp', 'areas_prioritarias_restauracao_paraiba_sul_sma_2018_pol.geojson'),
                      'restauracao-prioritaria-sma2018.geojson', 0.001,
                      lambda p: {'nome': 'Área prioritária para restauração (SMA 2018)',
                                 'prioridade': p.get('prioridade')},
                      filtro=lambda f: idx_limite.buscar(centroide(f['geometry'])) is not None)
    camada_de_arquivo(os.path.join(F, 'geoamb_unidades_conservacao_recorte.geojson'),
                      'unidades-conservacao.geojson', 0.001,
                      lambda p: {'nome': p.get('nome_uc', '').title(), 'esfera': p.get('esfera'),
                                 'categoria': p.get('categoria'),
                                 'ha_no_municipio': num(p.get('ha_no_municipio_calc'))})
    camada_de_arquivo(os.path.join(F, 'geoamb_favelas_ibge_2022.geojson'),
                      'fcu-eufrasio-fernandes.geojson', 0.0002,
                      lambda p: {'nome': p.get('nm_fcu'), 'populacao_2022': int(p['populacao_2022']),
                                 'domicilios_2022': int(p['domicilios_total_2022']),
                                 'area_ha': num(p.get('area_ha_calc'))})
    for nivel in (5, 6):
        camada_de_arquivo(os.path.join(F, 'geoamb_ottobacias_ana_recorte.geojson'),
                          f'ottobacias-nivel{nivel}.geojson', 0.0008,
                          lambda p, n=nivel: {'nome': f"Ottobacia nível {n}: {p.get(f'nunivotto{n}')}",
                                              'nivel5': p.get('nunivotto5'), 'nivel6': p.get('nunivotto6'),
                                              'area_no_municipio_km2': round(num(p.get('area_no_municipio_km2')) or 0, 3)})
    # Pontos CETESB (com coordenada conhecida) e estações SNIRH
    iqa_por_ponto = {}
    for x in iqa_recente:
        iqa_por_ponto.setdefault(x['ponto'], []).append(x)
    feats = []
    for codigo, regs in iqa_por_ponto.items():
        u = max(regs, key=lambda x: x['ano'])
        feats.append({'type': 'Feature', 'properties': {
            'nome': f"CETESB {codigo}", 'corpo_dagua': u['corpo_dagua'], 'local': u['local'],
            'iqa_mais_recente': u['iqa'], 'classe': u['classe'], 'ano': u['ano']},
            'geometry': {'type': 'Point', 'coordinates': [round(u['lon'], 5), round(u['lat'], 5)]}})
    gravar_geo('pontos-cetesb.geojson', feats)
    gravar_geo('estacoes-snirh.geojson', [
        {'type': 'Feature', 'properties': {'nome': f"{e['nome']} ({e['codigo']})", 'codigo': e['codigo'],
                                           'tipos': e['tipos'], 'area_drenagem_km2': e['area_drenagem_km2'],
                                           'ja_usada_na_ferramenta': e['ja_no_banco']},
         'geometry': {'type': 'Point', 'coordinates': [round(e['lon'], 5), round(e['lat'], 5)]}}
        for e in estacoes if e['lat'] is not None and e['lon'] is not None])
    if not args.pular_acevp_geo:
        camada_acevp()

    # ---------- setores enriquecidos (Meu bairro) ----------
    with open(os.path.join(GEO, 'setores.geojson'), encoding='utf-8') as f:
        setores = json.load(f)['features']
    def indice_geo(nome):
        with open(os.path.join(GEO, nome), encoding='utf-8') as f:
            return IndicePoligonos(json.load(f)['features'])
    idx_inund = indice_geo('suscetibilidade-inundacao.geojson')
    idx_mov = indice_geo('suscetibilidade-movimento.geojson')
    idx_enx = indice_geo('suscetibilidade-enxurradas.geojson')
    idx_uc = indice_geo('unidades-conservacao.geojson')
    with open(os.path.join(F, 'geoamb_ottobacias_ana_recorte.geojson'), encoding='utf-8') as f:
        idx_otto = IndicePoligonos(json.load(f)['features'])
    cem_coords = cem['coordenadas']
    def dist_km(a, b):  # a, b = [lat, lon]
        return round(math.hypot((a[0] - b[0]) * 110.574,
                                (a[1] - b[1]) * 111.320 * math.cos(math.radians(22.8))), 2)
    lista_setores = []
    for feat in setores:
        p = feat['properties']; c = centroide(feat['geometry'])  # [lon, lat]
        latlon = [round(c[1], 5), round(c[0], 5)] if c else None
        proximo = min(cem_coords.items(), key=lambda kv: dist_km(latlon, kv[1])) if latlon else (None, None)
        otto_props = idx_otto.buscar(c) or {}
        uc_props = idx_uc.buscar(c) or {}
        lista_setores.append({
            'setor': p['setor'], 'moradores': p.get('moradores'), 'domicilios': p.get('domicilios'),
            'area_km2': p.get('area_km2'), 'dist_rio_m': p.get('dist_rio_m'), 'centroide': latlon,
            'cemaden_proximo': proximo[0],
            'cemaden_dist_km': dist_km(latlon, proximo[1]) if latlon and proximo[1] else None,
            'susc_inundacao': (idx_inund.buscar(c) or {}).get('Classe'),
            'susc_movimento': (idx_mov.buscar(c) or {}).get('Classe'),
            'susc_enxurrada': idx_enx.buscar(c) is not None,
            'unidade_conservacao': uc_props.get('nome'),
            'ottobacia_nivel5': otto_props.get('nunivotto5'),
            'ottobacia_nivel6': otto_props.get('nunivotto6'),
            'fcu_eufrasio_fernandes': p['setor'].startswith('351840405000286')})
    saida['setores'] = {
        'meta': meta('IBGE, setores censitários 2022; suscetibilidade IPT/CPRM 2015; UCs CNUC; ottobacias ANA; pluviômetros CEMADEN',
                     'Censo 2022; carta de 2015', f"{len(lista_setores)} setores",
                     'Suscetibilidade, UC e ottobacia são as do centro do setor: setor grande pode ter partes em outra classe. Limites oficiais de bairros ainda não foram incorporados; por isso a busca é por setor e por pontos conhecidos.'),
        'lista': lista_setores}
    def setor_mais_proximo(latlon):
        return min(lista_setores, key=lambda s: dist_km(latlon, s['centroide']))['setor']
    planos = snapshot('planos')
    trechos = planos['tamandare']['trechos']
    tam_latlon = [sum(t['lat'] for t in trechos) / len(trechos),
                  sum(t['lon'] for t in trechos) / len(trechos)]
    queimadas = {b[0]: b[1] for b in planos['estiagem']['ocorrencias_2025']['bairros']}
    saida['bairros_conhecidos'] = [
        {'nome': 'Jardim Tamandaré (trechos do PLANCON)', 'setor': setor_mais_proximo(tam_latlon),
         'queimadas_2025': queimadas.get('Tamandaré'),
         'nota': 'Setor mais próximo dos trechos de risco do PLANCON; não é o limite oficial do bairro.'},
        {'nome': 'Núcleo Urbano da Rua Eufrásio Fernandes (FCU)',
         'setor': next((s['setor'] for s in lista_setores if s['fcu_eufrasio_fernandes']),
                       setor_mais_proximo(saida['fcu']['centroide'])),
         'queimadas_2025': None,
         'nota': 'Comunidade mapeada pelo IBGE no Censo 2022; setor associado 351840405000286.'}] + [
        {'nome': f'{nome} (pluviômetro CEMADEN)', 'setor': setor_mais_proximo(coord),
         'queimadas_2025': queimadas.get(nome.replace('Parque ', '').replace('Jardim ', '')),
         'nota': 'Setor onde fica o pluviômetro; referência de chuva do entorno.'}
        for nome, coord in cem_coords.items()]

    with open(os.path.join(RAIZ, 'data', 'fontes.json'), 'w', encoding='utf-8') as f:
        json.dump(saida, f, ensure_ascii=False, separators=(',', ':'))
    print('data/fontes.json:', os.path.getsize(os.path.join(RAIZ, 'data', 'fontes.json')) // 1024, 'KB')

    # ---------- catalogo.json regenerado do banco ----------
    if os.path.exists(BANCO):
        con = sqlite3.connect(f'file:{BANCO}?mode=ro', uri=True)
        tabelas = [{'tabela': nome, 'registros': con.execute(
            f'SELECT COUNT(*) FROM "{nome}"').fetchone()[0]}
            for (nome,) in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        con.close()
        catalogo = {'meta': {'fonte': 'Inventário do banco de clima de Guaratinguetá (alertas.db)',
                             'periodo': 'gerado na data acima', 'cobertura': f'{len(tabelas)} tabelas',
                             'ressalvas': 'Contagens no momento da geração do snapshot.',
                             'gerado_em': args.data},
                    'tabelas': tabelas}
        with open(os.path.join(RAIZ, 'data', 'catalogo.json'), 'w', encoding='utf-8') as f:
            json.dump(catalogo, f, ensure_ascii=False, separators=(',', ':'))
        print(f'data/catalogo.json: {len(tabelas)} tabelas')
    else:
        print('alertas.db ausente: catalogo.json mantido')


if __name__ == '__main__':
    main()
