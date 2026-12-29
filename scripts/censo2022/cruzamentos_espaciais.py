# -*- coding: utf-8 -*-
"""Cruzamentos espaciais por setor: risco IG inundacao e escorregamento,
mancha Mottas C1, distancia ao rio (FBDS) e altitude media (Copernicus DSM).
Projecao metrica aproximada local (equiretangular centrada no municipio)."""
import json, math
from shapely.geometry import shape, Point
from shapely.validation import make_valid
def fix(g):
    return g if g.is_valid else make_valid(g)
from shapely.ops import unary_union
import rasterio

LAT0, LON0 = -22.81, -45.19
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110540.0
def proj(g):
    from shapely.affinity import scale
    return scale(g, xfact=KX, yfact=KY, origin=(LON0, LAT0))
def load(p):
    return json.load(open(p))
REPO = '/home/hatch/workspace/observatorio-guaratingueta/data/geografia/'
malha = load('/home/hatch/workspace/censo2022-setores/processado/setores_malha.geojson')
risco_in = unary_union([fix(proj(shape(f["geometry"]))) for f in load(REPO+"risco-ig-inundacao.geojson")["features"]])
risco_es = unary_union([fix(proj(shape(f["geometry"]))) for f in load(REPO+"risco-ig-escorregamento.geojson")["features"]])
mancha = unary_union([fix(proj(shape(f["geometry"]))) for f in load(REPO+"mottas-mancha-c1.geojson")["features"]])
rios = [proj(shape(f['geometry'])) for f in load(REPO+'rios-simples.geojson')['features']]
from shapely.ops import unary_union as uu
rios_u = uu(rios)
dsm = rasterio.open('/home/hatch/workspace/user/clima/alertas/geo/Copernicus_DSM_S23_00_W046_00.tif')
out = {}
for f in malha['features']:
    cod = f['properties']['setor']
    g = fix(proj(shape(f["geometry"])))
    area = g.area
    def frac(poly):
        try: return round(g.intersection(poly).area / area, 4) if area else 0.0
        except Exception: return 0.0
    cen = g.centroid
    dist = cen.distance(rios_u)
    lon = cen.x / KX + LON0; lat = cen.y / KY + LAT0
    alt = None
    try:
        v = list(dsm.sample([(lon, lat)]))[0][0]
        alt = round(float(v), 1) if v > -1000 else None
    except Exception: pass
    out[cod] = {"frac_inundacao_ig": frac(risco_in), "frac_escorregamento_ig": frac(risco_es),
                "frac_mancha_mottas_c1": frac(mancha), "dist_rio_m": round(dist),
                "altitude_m": alt, "area_km2_calc": round(area/1e6, 4)}
json.dump(out, open('/home/hatch/workspace/censo2022-setores/processado/setores_espacial.json','w'), ensure_ascii=False, indent=1)
n_in = sum(1 for v in out.values() if v['frac_inundacao_ig'] > 0)
n_es = sum(1 for v in out.values() if v['frac_escorregamento_ig'] > 0)
n_mo = sum(1 for v in out.values() if v['frac_mancha_mottas_c1'] > 0)
print(f"setores com inundacao IG: {n_in}, escorregamento: {n_es}, mancha Mottas: {n_mo}, total {len(out)}")
