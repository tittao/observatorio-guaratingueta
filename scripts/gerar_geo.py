#!/usr/bin/env python3
"""Converte shapefiles FBDS e IPT/CPRM para GeoJSON WGS84 simplificado (<2 MB/arquivo).
Requer pyshp, pyproj e shapely. Origens em ~/workspace/user/clima/alertas/{fbds,geo}.
Propriedades são preservadas (a v0.1 quebrava por removê-las)."""
import json, os, sys, zipfile, tempfile
sys.path.insert(0, '/tmp/pylibs')
import shapefile
from pyproj import Transformer
from shapely.geometry import shape, mapping

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.expanduser('~/workspace/user/clima/alertas')
SAIDA = os.path.join(RAIZ, 'data', 'geografia')
tr = Transformer.from_crs('EPSG:31983', 'EPSG:4326', always_xy=True)  # SIRGAS 2000 / UTM 23S

def reprojetar(geom):
    from shapely.ops import transform
    return transform(lambda x, y, z=None: tr.transform(x, y), geom)

def rnd(o):
    if isinstance(o, float): return round(o, 5)
    if isinstance(o, list): return [rnd(x) for x in o]
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
    return o

def converter(caminho_shp, nome_saida, tol, campos=None, filtro=None, limite_mb=1.9):
    sf = shapefile.Reader(caminho_shp, encoding='utf-8', encodingErrors='replace')
    nomes = [f[0] for f in sf.fields[1:]]
    feats = []
    for rec, shp in zip(sf.records(), sf.shapes()):
        props = dict(zip(nomes, list(rec)))
        if filtro and not filtro(props): continue
        try:
            g = shape(shp.__geo_interface__)
        except Exception:
            continue
        if g.is_empty: continue
        g = reprojetar(g).simplify(tol, preserve_topology=True)
        if g.is_empty: continue
        if campos: props = {k: props.get(k) for k in campos}
        props = {k: (float(v) if isinstance(v, float) else v) for k, v in props.items()}
        feats.append({'type': 'Feature', 'properties': props, 'geometry': mapping(g)})
    obj = rnd({'type': 'FeatureCollection', 'features': feats})
    s = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    destino = os.path.join(SAIDA, nome_saida)
    with open(destino, 'w', encoding='utf-8') as f: f.write(s)
    print(nome_saida, len(feats), 'feições', len(s), 'bytes', 'OK' if len(s) < limite_mb * 1e6 else 'GRANDE')
    return len(s)

os.makedirs(SAIDA, exist_ok=True)
hidro = os.path.join(BASE, 'fbds', 'HIDROGRAFIA')
# Cursos d'água: rios duplos (polígonos) + trechos simples a partir de ~0,5 km
converter(os.path.join(hidro, 'SP_3518404_RIOS_DUPLOS.shp'), 'rios-duplos.geojson', 0.0002)
sf = shapefile.Reader(os.path.join(hidro, 'SP_3518404_RIOS_SIMPLES.shp'), encoding='utf-8', encodingErrors='replace')
print('campos rios simples:', [f[0] for f in sf.fields[1:]])
converter(os.path.join(hidro, 'SP_3518404_RIOS_SIMPLES.shp'), 'rios-simples.geojson', 0.001, campos=['HIDRO','COMP_KM'], filtro=lambda p: (p.get('COMP_KM') or 0) >= 0.2)
converter(os.path.join(BASE, 'fbds', 'APP', 'SP_3518404_APP.shp'), 'app.geojson', 0.002, campos=['HIDRO','APP_M','AREA_HA'], filtro=lambda p: (p.get('AREA_HA') or 0) >= 2)
converter(os.path.join(hidro, 'SP_3518404_NASCENTES.shp'), 'nascentes.geojson', 0, campos=['HIDRO'])
# Suscetibilidade IPT/CPRM 2015
zip_sig = os.path.join(BASE, 'geo', 'sig_guaratingueta_sp_suscet.zip')
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(zip_sig) as z:
        alvos = [n for n in z.namelist() if n.startswith('12.Suscetibilidade/Suscetibilidade')
                 and n.rsplit('.', 1)[-1] in ('shp', 'shx', 'dbf', 'prj', 'cpg')]
        z.extractall(tmp, alvos)
    pasta = os.path.join(tmp, '12.Suscetibilidade')
    for arq in sorted(os.listdir(pasta)):
        if arq.endswith('.shp'):
            sf = shapefile.Reader(os.path.join(pasta, arq), encoding='latin-1', encodingErrors='replace')
            print(arq, len(sf), [f[0] for f in sf.fields[1:]])
    converter(os.path.join(pasta, 'SuscetibilidadeInundacao.shp'), 'suscetibilidade-inundacao.geojson', 0.001)
    converter(os.path.join(pasta, 'SuscetibilidadeMovimentoDeMassa.shp'), 'suscetibilidade-movimento.geojson', 0.002)
    converter(os.path.join(pasta, 'SuscetibilidadeEnxurradas.shp'), 'suscetibilidade-enxurradas.geojson', 0.001)
