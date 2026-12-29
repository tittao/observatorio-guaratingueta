# -*- coding: utf-8 -*-
"""Monta a base setorial de Guaratinguetá a partir dos Agregados por Setores
Censitários do Censo 2022 (IBGE), arquivos filtrados do município 3518404."""
import csv, json, os
BASE = os.path.expanduser("~/workspace/censo2022-setores/filtrado")
def load(name):
    with open(os.path.join(BASE, name + ".csv"), encoding="utf-8") as f:
        rdr = csv.DictReader(f, delimiter=";")
        out = {}
        for r in rdr:
            key = list(r.values())[0].strip().strip('"')
            out[key] = r
        return out
def num(v):
    if v is None: return None
    v = str(v).strip().strip('"')
    if v in ("", "X", "x", ".", "-"): return None
    try: return float(v.replace(",", "."))
    except ValueError: return None
basico = load("basico"); raca = load("cor_ou_raca"); demo = load("demografia")
dom2 = load("domicilio2"); alfa = load("alfabetizacao"); renda = load("renda")
setores = {}
for cod, b in basico.items():
    if len(cod) != 15: continue
    s = {"setor": cod, "situacao": b.get("SITUACAO"), "bairro_ibge": b.get("NM_BAIRRO") or None,
         "area_km2": num(b.get("AREA_KM2")), "pessoas": num(b.get("v0001") or b.get("V0001"))}
    r = raca.get(cod, {})
    s["branca"] = num(r.get("V01317")); s["preta"] = num(r.get("V01318"))
    s["amarela"] = num(r.get("V01319")); s["parda"] = num(r.get("V01320"))
    s["indigena"] = num(r.get("V01321"))
    tot = sum(x or 0 for x in [s["branca"], s["preta"], s["amarela"], s["parda"], s["indigena"]])
    s["pop_cor_declarada"] = tot if tot else None
    s["negros"] = (s["preta"] or 0) + (s["parda"] or 0)
    s["pct_negros"] = round(100 * s["negros"] / tot, 2) if tot else None
    s["pct_branca"] = round(100 * (s["branca"] or 0) / tot, 2) if tot else None
    dm = demo.get(cod, {})
    s["homens"] = num(dm.get("V01007")); s["mulheres"] = num(dm.get("V01008"))
    d2 = dom2.get(cod, {})
    s["dom_total_resp_raca"] = None
    resp = {}
    for nome, base in [("branca", 0), ("preta", 1), ("amarela", 2), ("parda", 3), ("indigena", 4)]:
        resp[nome] = num(raca.get(cod, {}).get(f"V013{32+base}"))
    s["dom_resp"] = resp
    tot_resp = sum(v or 0 for v in resp.values())
    s["dom_resp_total"] = tot_resp if tot_resp else None
    agua = {n: num(d2.get(f"V001{43+i}")) for i, n in enumerate(["branca","preta","amarela","parda","indigena"])}
    esg  = {n: num(d2.get(f"V003{41+i}")) for i, n in enumerate(["branca","preta","amarela","parda","indigena"])}
    s["dom_agua_rede"] = agua; s["dom_esgoto_rede"] = esg
    s["dom_dppo"] = num(d2.get("V00090"))  # placeholder substituido abaixo se existir
    a = alfa.get(cod, {})
    sabe = {n: num(a.get(f"V009{2+2*i:02d}")) for i, n in enumerate(["branca","preta","amarela","parda","indigena"])}
    nsabe = {n: num(a.get(f"V009{3+2*i:02d}")) for i, n in enumerate(["branca","preta","amarela","parda","indigena"])}
    s["alfab_sabe"] = sabe; s["alfab_nao_sabe"] = nsabe
    rd = renda.get(cod, {})
    s["renda_media_resp"] = num(rd.get("V06004")); s["renda_mediana_resp"] = num(rd.get("V06006"))
    setores[cod] = s
json.dump(setores, open(os.path.expanduser("~/workspace/censo2022-setores/processado/setores_atributos.json"), "w"), ensure_ascii=False, indent=1)
print("setores:", len(setores))
pop = sum(s["pessoas"] or 0 for s in setores.values())
print("populacao total somada:", pop)
neg = sum(s["negros"] or 0 for s in setores.values()); bra = sum(s["branca"] or 0 for s in setores.values())
pre = sum(s["preta"] or 0 for s in setores.values()); par = sum(s["parda"] or 0 for s in setores.values())
ind = sum(s["indigena"] or 0 for s in setores.values()); ama = sum(s["amarela"] or 0 for s in setores.values())
print(f"branca {bra:.0f} preta {pre:.0f} parda {par:.0f} amarela {ama:.0f} indigena {ind:.0f} negros {neg:.0f}")
