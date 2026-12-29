# -*- coding: utf-8 -*-
"""Extrai os 251 setores de Guaratinguetá do GPKG nacional e grava GeoJSON
leve (coordenadas com 5 casas) em processado/setores_malha.geojson."""
import sqlite3, json, struct
from shapely.wkb import loads as wkb_loads
from shapely.geometry import mapping
c = sqlite3.connect('/home/hatch/workspace/censo2022-setores/bruto/BR_setores_CD2022.gpkg')
rows = c.execute("select CD_SETOR, NM_BAIRRO, SITUACAO, v0001, geom from BR_setores_CD2022 where CD_SETOR like '3518404%'").fetchall()
def parse(blob):
    # cabecalho GPKG: 'GP', versao, flags, srs, envelope variavel
    flags = blob[3]
    env_size = [0, 32, 48, 64][(flags >> 1) & 0b111]
    return wkb_loads(blob[8 + env_size:])
feats = []
for cod, bairro, sit, v1, blob in rows:
    g = parse(blob)
    m = mapping(g)
    def rnd(o):
        if isinstance(o, float): return round(o, 5)
        if isinstance(o, list): return [rnd(x) for x in o]
        if isinstance(o, tuple): return [rnd(x) for x in o]
        return o
    m = {"type": m["type"], "coordinates": rnd(m["coordinates"])}
    feats.append({"type": "Feature", "properties": {"setor": cod, "bairro_ibge": bairro or None,
                "situacao": sit, "pessoas_malha": v1}, "geometry": m})
out = {"type": "FeatureCollection", "features": feats}
json.dump(out, open('/home/hatch/workspace/censo2022-setores/processado/setores_malha.geojson', 'w'), ensure_ascii=False)
print("features:", len(feats))
