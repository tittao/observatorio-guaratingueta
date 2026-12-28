#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Coletor mensal INPE/CPTEC — Guaratinguetá (IBGE 3518404) — Observatório v1.8 Beta.

Somente biblioteca padrão (urllib). Fontes públicas, sem chave:
  - PRODES Mata Atlântica ........ TerraBrasilis GeoServer WFS 2.0 (GeoJSON)
  - DETER ........................ sem cobertura p/ Mata Atlântica (verificação mensal)
  - BDQueimadas focos ............ CSV mensal nacional (streaming, filtro município)
  - Área queimada AQ1KM .......... CSV por bioma (contexto; não há recorte municipal)
  - Risco de fogo ................ listagem NetCDF/TIF (grade; sem extração municipal)
  - SISAM qualidade do ar ........ API JSON do portal (6 poluentes, previsão 0–120 h)
  - Brazil Data Cube ............. STAC https://data.inpe.br/bdc/stac/v1/
  - CPTEC ........................ XML de previsão por cidade (id 2238) + catálogo

Degradação: cada bloco é coletado isolado. Se um bloco falhar, o bloco anterior
do inpe.json é preservado e ganha "_erro_ultima_coleta"; os demais atualizam.
A série de focos e o histórico de snapshots SISAM são fundidos (merge), nunca
apagados. Escrita atômica (tmp + rename).

Uso mensal (cron):  python3 coletor_inpe.py
Carga inicial:      python3 coletor_inpe.py --meses-queimadas 36
"""
import argparse
import csv
import io
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import VERSAO, gravar_json  # noqa: E402

MUNICIPIO = {"nome": "Guaratinguetá", "uf": "SP", "codigo_ibge": 3518404}
# bbox do município (malha IBGE qualidade máxima, conferida 2026-12-28)
BBOX = [-45.4402, -23.0154, -45.0293, -22.6114]
UA = {"User-Agent": "ObservatorioGuaratingueta/1.8 coletor-inpe (dados publicos)"}
TZ = ZoneInfo("America/Sao_Paulo")


def agora_iso():
    return datetime.now(TZ).isoformat(timespec="seconds")


def baixar(url, timeout=90, tentativas=3, dados=None, tipo=None):
    """GET/POST com retry simples. Retorna (status, headers, bytes)."""
    ultimo = None
    for i in range(tentativas):
        req = urllib.request.Request(url, headers=dict(UA), data=dados)
        if tipo:
            req.add_header("Content-Type", tipo)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.headers, r.read()
        except Exception as e:  # HTTPError, URLError, timeout...
            ultimo = e
            if i < tentativas - 1:
                time.sleep(2 * (i + 1))
    raise ultimo


def baixar_json(url, **kw):
    _, _, d = baixar(url, **kw)
    return json.loads(d.decode("utf-8"))


# ---------------------------------------------------------------- geometria
def aneis(geom):
    """Anéis externos de Polygon/MultiPolygon GeoJSON."""
    if not geom:
        return []
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    if geom["type"] == "MultiPolygon":
        return [p[0] for p in geom["coordinates"] if p]
    return []


def centroide_anel(anel):
    """Centroide (shoelace) e área com sinal, em graus² (suficiente p/ atribuir)."""
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(anel, anel[1:] + anel[:1]):
        cruz = x1 * y2 - x2 * y1
        a += cruz
        cx += (x1 + x2) * cruz
        cy += (y1 + y2) * cruz
    a /= 2.0
    if abs(a) < 1e-14:
        xs = [p[0] for p in anel]
        ys = [p[1] for p in anel]
        return (sum(xs) / len(xs), sum(ys) / len(ys)), 0.0
    return (cx / (6 * a), cy / (6 * a)), a


def centroide_geom(geom):
    tot = sx = sy = 0.0
    for anel in aneis(geom):
        (cx, cy), a = centroide_anel(anel)
        w = abs(a)
        sx += cx * w
        sy += cy * w
        tot += w
    if tot == 0:
        return None
    return sx / tot, sy / tot


def ponto_no_anel(pt, anel):
    x, y = pt
    dentro = False
    for (x1, y1), (x2, y2) in zip(anel, anel[1:] + anel[:1]):
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xin:
                dentro = not dentro
    return dentro


def malha_municipal():
    url = ("https://servicodados.ibge.gov.br/api/v3/malhas/municipios/3518404"
           "?formato=application/vnd.geo+json&qualidade=maxima")
    g = baixar_json(url, timeout=60)
    geom = g["features"][0]["geometry"]
    return aneis(geom)


# ---------------------------------------------------------------- PRODES
def coletar_prodes():
    aneis_mun = malha_municipal()
    base = "https://terrabrasilis.dpi.inpe.br/geoserver/ows"
    bbox = ",".join(str(v) for v in BBOX) + ",EPSG:4326"
    feats, inicio = [], 0
    while True:
        params = {
            "service": "WFS", "version": "2.0.0", "request": "GetFeature",
            "typeNames": "prodes-mata-atlantica-nb:yearly_deforestation",
            "outputFormat": "application/json", "count": "500",
            "startIndex": str(inicio), "bbox": bbox,
        }
        j = baixar_json(base + "?" + urllib.parse.urlencode(params), timeout=180)
        lote = j.get("features", [])
        feats.extend(lote)
        if len(lote) < 500:
            break
        inicio += 500

    por_ano = defaultdict(lambda: {"n": 0, "area": 0.0, "classes": Counter(),
                                   "satelites": Counter()})
    dentro = fora = sem_centroide = 0
    for f in feats:
        c = centroide_geom(f.get("geometry"))
        if c is None:
            sem_centroide += 1
            continue
        if not any(ponto_no_anel(c, a) for a in aneis_mun):
            fora += 1
            continue
        dentro += 1
        p = f["properties"]
        ano = p.get("year")
        reg = por_ano[ano]
        reg["n"] += 1
        reg["area"] += float(p.get("area_km") or 0)
        reg["classes"][p.get("main_class") or "?"] += 1
        reg["satelites"][p.get("satellite") or "?"] += 1

    serie = []
    for ano in sorted(k for k in por_ano if k is not None):
        r = por_ano[ano]
        serie.append({
            "ano_prodes": ano,
            "periodo": f"ago/{ano - 1}–jul/{ano}",
            "poligonos": r["n"],
            "area_km2": round(r["area"], 4),
            "area_ha": round(r["area"] * 100, 2),
            "classes": dict(r["classes"]),
            "satelites": dict(r["satelites"]),
        })
    total = round(sum(s["area_km2"] for s in serie), 4)
    return {
        "status": "ok",
        "fonte": "INPE/PRODES Mata Atlântica (BiomasBR) via TerraBrasilis WFS",
        "camada_wfs": "prodes-mata-atlantica-nb:yearly_deforestation",
        "url_wfs": "https://terrabrasilis.dpi.inpe.br/geoserver/ows",
        "portal": "https://terrabrasilis.dpi.inpe.br/",
        "metodo_recorte": ("Polígonos cuja centroide cai dentro da malha municipal "
                           "IBGE (qualidade máxima); área = atributo oficial area_km "
                           "do polígono inteiro. Polígonos de borda podem cruzar o "
                           "limite — erro pequeno frente ao tamanho dos polígonos."),
        "poligonos_no_bbox": len(feats),
        "poligonos_atribuidos_municipio": dentro,
        "poligonos_centroide_fora": fora,
        "poligonos_sem_centroide": sem_centroide,
        "serie_anual": serie,
        "total_area_km2": total,
        "total_area_ha": round(total * 100, 2),
        "anos": [serie[0]["ano_prodes"], serie[-1]["ano_prodes"]] if serie else None,
        "ressalvas": [
            "Ano PRODES vai de 1º/ago a 31/jul do ano nomeado.",
            "Até 2016 o PRODES Mata Atlântica foi mapeado em intervalos plurianuais; "
            "comparar totais brutos entre anos exige cautela.",
            "Supressão de vegetação nativa mapeada por satélite; não julga legalidade.",
        ],
        "coletado_em": agora_iso(),
    }


# ---------------------------------------------------------------- DETER
def coletar_deter():
    """DETER não cobre Mata Atlântica; verifica mensalmente se a camada surgiu."""
    url = ("https://terrabrasilis.dpi.inpe.br/geoserver/deter-mata-atlantica-nb/wfs"
           "?service=WFS&version=2.0.0&request=GetCapabilities")
    try:
        status, _, _ = baixar(url, timeout=60, tentativas=1)
        verificacao = f"HTTP {status} — camada pode ter surgido; revisar coletor"
        lacuna = status != 200
    except Exception as e:
        verificacao = f"HTTP {getattr(e, 'code', 'erro')} em {date.today().isoformat()}"
        lacuna = True
    return {
        "status": "lacuna_estrutural" if lacuna else "verificar",
        "fonte": "INPE/DETER (BiomasBR) via TerraBrasilis",
        "cobertura": "Amazônia, Cerrado e Pantanal apenas — Mata Atlântica fora",
        "verificacao_camada_mata_atlantica": verificacao,
        "camadas_existentes": ["deter-amz:deter_amz", "deter-cerrado-nb:deter_cerrado"],
        "expansao_anunciada": ("Projeto SIM-Biomas (Fundo Amazônia, anunciado out/2026) "
                               "prevê expandir o DETER para Caatinga, Mata Atlântica e Pampa"),
        "rota": "https://terrabrasilis.dpi.inpe.br/ (monitorar surgimento da camada)",
        "alternativas_fora_inpe": ["SAD Mata Atlântica (SOS Mata Atlântica/ArcPlan)",
                                   "MapBiomas Alerta"],
        "coletado_em": agora_iso(),
    }


# ---------------------------------------------------------------- BDQueimadas
def meses_ate(n, ref=None):
    ref = ref or date.today()
    out, ano, mes = [], ref.year, ref.month
    for _ in range(n):
        out.append((ano, mes))
        mes -= 1
        if mes == 0:
            ano, mes = ano - 1, 12
    return list(reversed(out))


def focos_do_mes(ano, mes):
    """Streaming do CSV nacional mensal; só guarda linhas do município."""
    url = ("https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/mensal/"
           f"Brasil/focos_mensal_br_{ano}{mes:02d}.csv")
    req = urllib.request.Request(url, headers=dict(UA))
    alvo = b",3518404,"
    linhas, cabecalho, last_mod = [], None, None
    with urllib.request.urlopen(req, timeout=300) as r:
        last_mod = r.headers.get("Last-Modified")
        resto = b""
        while True:
            bloco = r.read(1 << 20)
            if not bloco:
                break
            partes = (resto + bloco).split(b"\n")
            resto = partes.pop()
            for bruta in partes:
                if cabecalho is None:
                    cabecalho = bruta.decode("utf-8", "replace").strip().split(",")
                    continue
                if alvo in bruta:
                    linhas.append(bruta.decode("utf-8", "replace").strip())
        if resto and alvo in resto:
            linhas.append(resto.decode("utf-8", "replace").strip())
    reg = {
        "mes": f"{ano}-{mes:02d}",
        "arquivo": url.rsplit("/", 1)[-1],
        "arquivo_modificado_em": last_mod,
        "focos_todos_satelites": len(linhas),
        "focos_aqua_m_t": 0,
        "focos_satelite_referencia_aqua_m_t": 0,
        "episodios_agrupados_estimados": None,
        "por_satelite": {},
        "risco_fogo_max_nos_focos": None,
        "risco_fogo_medio_nos_focos": None,
        "frp_max_mw": None,
        "dias_sem_chuva_max_nos_focos": None,
        "primeiro_foco_gmt": None,
        "ultimo_foco_gmt": None,
    }
    riscos, frps, dias, datas, pontos = [], [], [], [], []
    for linha in linhas:
        campos = next(csv.reader(io.StringIO(linha)))
        d = dict(zip(cabecalho, [c.strip() for c in campos]))
        sat = d.get("satelite", "?")
        reg["por_satelite"][sat] = reg["por_satelite"].get(sat, 0) + 1
        if sat == "AQUA_M-T":
            reg["focos_aqua_m_t"] += 1
        for chave, lista, lo, hi in (("risco_fogo", riscos, 0.0, 1.0),
                                     ("frp", frps, 0.0, None),
                                     ("numero_dias_sem_chuva", dias, 0.0, None)):
            try:
                v = float(d[chave])
            except (KeyError, ValueError):
                continue
            if v >= lo and (hi is None or v <= hi):  # descarta sentinelas (-999)
                lista.append(v)
        if d.get("data_hora_gmt"):
            datas.append(d["data_hora_gmt"])
        try:
            pontos.append((datetime.fromisoformat(d["data_hora_gmt"]),
                           float(d["lat"]), float(d["lon"])))
        except (KeyError, TypeError, ValueError):
            pass
    if riscos:
        reg["risco_fogo_max_nos_focos"] = max(riscos)
        reg["risco_fogo_medio_nos_focos"] = round(sum(riscos) / len(riscos), 3)
    if frps:
        reg["frp_max_mw"] = max(frps)
    if dias:
        reg["dias_sem_chuva_max_nos_focos"] = max(dias)
    if datas:
        reg["primeiro_foco_gmt"] = min(datas)
        reg["ultimo_foco_gmt"] = max(datas)
    reg["focos_satelite_referencia_aqua_m_t"] = reg["focos_aqua_m_t"]
    # Episódios agrupados (estimativa simples, v1.8): somar satélites
    # duplica o mesmo evento; agrupamento guloso de detecções a até
    # 1,5 km e até 3 h de outra do episódio. Não é área queimada.
    episodios = []
    for quando, lat, lon in sorted(pontos):
        for ep in episodios:
            if abs((quando - ep[0]).total_seconds()) > 3 * 3600:
                continue
            dlat = (lat - ep[1]) * 111.0
            dlon = (lon - ep[2]) * 111.0 * math.cos(math.radians(lat))
            if math.hypot(dlat, dlon) <= 1.5:
                ep[0] = max(ep[0], quando)
                break
        else:
            episodios.append([quando, lat, lon])
    reg["episodios_agrupados_estimados"] = len(episodios) if pontos else None
    reg["metodo_agrupamento"] = ("guloso: até 1,5 km e até 3 h entre "
                                 "detecções do episódio; estimativa")
    return reg


def area_queimada_aq1km():
    url = ("https://dataserver-coids.inpe.br/queimadas/queimadas/area_queimada/"
           "AQ1km/csv/aq1km_biomas_v1.csv")
    _, _, d = baixar(url, timeout=90)
    linhas = list(csv.DictReader(io.StringIO(d.decode("utf-8", "replace"))))
    mensais = [l for l in linhas if (l.get("Ano") or "").strip().isdigit()
               and (l.get("Mês") or "").strip().isdigit()]
    def val(l):
        try:
            return float(str(l.get("Mata Atlântica", "")).replace(".", "").replace(",", ".")
                         if str(l.get("Mata Atlântica", "")).count(",") else l["Mata Atlântica"])
        except Exception:
            return None
    ultimos = mensais[-13:]
    return {
        "produto": "AQ1KM (MODIS/VIIRS 1 km, mensal desde set/2002)",
        "recorte_disponivel": "somente por bioma — sem recorte municipal no CSV público",
        "unidade": "km² (conforme portal do Programa Queimadas)",
        "mata_atlantica_ultimos_13_meses": [
            {"ano": int(l["Ano"]), "mes": int(l["Mês"]), "area_km2": val(l)}
            for l in ultimos],
        "url": url,
    }


def risco_fogo_grade():
    base = ("https://dataserver-coids.inpe.br/queimadas/queimadas/"
            "riscofogo_meteorologia/")
    _, _, d = baixar(base + "observado/risco_fogo/", timeout=90)
    hrefs = re.findall(r'href="([^"]+)"', d.decode("utf-8", "replace"))
    ncs = sorted(h for h in hrefs if h.endswith(".nc"))
    _, _, d2 = baixar(base + "previsto/risco_fogo/", timeout=90)
    tifs = sorted(h for h in re.findall(r'href="([^"]+)"', d2.decode("utf-8", "replace"))
                  if h.endswith(".tif"))
    ultimo = ncs[-1] if ncs else None
    m = re.search(r"(\d{8})\.nc$", ultimo or "")
    return {
        "produto": "Modelo de risco de fogo INPE (grade diária NetCDF; previsão GeoTIFF)",
        "ultimo_observado": ultimo,
        "data_ultimo_observado": (f"{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]}"
                                  if m else None),
        "previsto_arquivos": tifs,
        "recorte_municipal": ("não extraído: grade binária (NetCDF/GeoTIFF) exige "
                              "biblioteca geoespacial fora da stdlib; risco nos focos "
                              "do município vem na série de focos"),
        "rota": base,
    }


def coletar_bdqueimadas(anterior, n_meses):
    serie_ant = {}
    if anterior:
        for r in anterior.get("focos", {}).get("serie_mensal", []):
            serie_ant[r["mes"]] = r
    erros = {}
    for ano, mes in meses_ate(n_meses):
        try:
            reg = focos_do_mes(ano, mes)
            serie_ant[reg["mes"]] = reg
            print(f"  focos {reg['mes']}: {reg['focos_todos_satelites']} "
                  f"(AQUA_M-T {reg['focos_aqua_m_t']})", flush=True)
        except Exception as e:
            erros[f"{ano}-{mes:02d}"] = f"{type(e).__name__}: {e}"
    serie = [serie_ant[k] for k in sorted(serie_ant)]
    if not serie:
        raise RuntimeError(f"nenhum mês de focos coletado: {erros}")
    anual = {}
    for r in serie:
        a = r["mes"][:4]
        anual.setdefault(a, {"ano": int(a), "meses": 0, "focos_todos_satelites": 0,
                             "focos_aqua_m_t": 0})
        anual[a]["meses"] += 1
        anual[a]["focos_todos_satelites"] += r["focos_todos_satelites"]
        anual[a]["focos_aqua_m_t"] += r["focos_aqua_m_t"]
    bloco = {
        "status": "ok" if not erros else "parcial",
        "fonte": "INPE/Programa Queimadas — BDQueimadas (CSV mensal nacional)",
        "portal": "https://www.inpe.br/queimadas/bdqueimadas/",
        "filtro": "municipio_id = 3518404",
        "focos": {
            "serie_mensal": serie,
            "resumo_anual": [anual[k] for k in sorted(anual)],
            "erros_meses": erros or None,
        },
        "ressalvas": [
            "Foco de calor é pixel quente detectado, não área queimada nem incêndio confirmado.",
            "Todos-satélites soma detecções de vários sensores (duplica o mesmo evento); "
            "AQUA_M-T é o satélite de referência das estatísticas oficiais "
            "(focos_satelite_referencia_aqua_m_t); sem detecção dele, usar "
            "por_satelite/episodios_agrupados_estimados, não o total.",
            "Mês corrente é parcial e o arquivo é reescrito ao longo do mês.",
            "risco_fogo/dias_sem_chuva/frp são atributos no ponto do foco, não média municipal.",
        ],
        "coletado_em": agora_iso(),
    }
    for nome, fn in (("area_queimada", area_queimada_aq1km),
                     ("risco_fogo", risco_fogo_grade)):
        try:
            bloco[nome] = fn()
        except Exception as e:
            bloco[nome] = {"status": "erro", "erro": f"{type(e).__name__}: {e}"}
            if anterior and anterior.get(nome) and anterior[nome].get("status") != "erro":
                bloco[nome] = anterior[nome]
                bloco[nome]["_erro_ultima_coleta"] = f"{type(e).__name__}: {e}"
    bloco["area_queimada_municipal"] = {
        "status": "lacuna",
        "motivo": ("AQ30M (30 m) publica cicatrizes por cena Landsat, hoje concentradas "
                   "no Cerrado; a cena 218/076 (Guaratinguetá) não consta no diretório "
                   "2025. AQ1KM público é só por bioma."),
        "rota": ("https://dataserver-coids.inpe.br/queimadas/queimadas/area_queimada/ "
                 "— ou MapBiomas Fogo (fora do INPE) para recorte municipal"),
    }
    return bloco


# ---------------------------------------------------------------- SISAM
POLUENTES = [("pm25", "MP2.5"), ("pm10", "MP10"), ("o3", "O3"),
             ("no2", "NO2"), ("so2", "SO2"), ("co", "CO")]
HORIZONTES = [0, 24, 48, 72, 96, 120]


def coletar_sisam(anterior):
    hoje = date.today().isoformat()
    snapshot = {"data_base": hoje, "poluentes": {}}
    for ep, rotulo in POLUENTES:
        valores, meta_pol, faixas = {}, None, None
        for h in HORIZONTES:
            url = (f"https://data.inpe.br/queimadas/sisam/api/pollution/{ep}"
                   f"?data={hoje}&forecast=forecast{h}")
            j = baixar_json(url, timeout=120)
            chave = next(k for k in j if k.endswith("_data"))
            hit = next((m for m in j[chave].get("municipios", [])
                        if m.get("CD_MUN") == 3518404), None)
            campo = next((k for k in (hit or {}) if k.endswith(f"forecast_{h}")), None)
            valores[f"+{h}h"] = hit.get(campo) if hit and campo else None
            if h == 0:
                meta_pol = j.get("faixas", {}).get("poluente")
                faixas = j.get("faixas", {}).get("faixas")
        nivel = None
        v0 = valores.get("+0h")
        if v0 is not None and faixas:
            for f in faixas:
                if f["concentracao_min"] <= v0 <= f["concentracao_max"]:
                    nivel = f["nivel"]["descricao"]
                    break
        snapshot["poluentes"][rotulo] = {
            "valores": valores, "unidade": (meta_pol or {}).get("unidade_medida"),
            "periodo_referencia": (meta_pol or {}).get("periodo_referencia"),
            "nivel_hoje": nivel, "faixas": faixas,
        }
    historico = []
    if anterior:
        historico = [s for s in anterior.get("historico_snapshots", [])
                     if s.get("data_base") != hoje]
    historico.append(snapshot)
    historico = sorted(historico, key=lambda s: s["data_base"])[-400:]
    return {
        "status": "ok",
        "fonte": "INPE/SISAM — Sistema de Informações Ambientais Integrado à Saúde",
        "portal": "https://data.inpe.br/queimadas/sisam/",
        "api": "https://data.inpe.br/queimadas/sisam/api/pollution/{pm25|pm10|o3|no2|so2|co}?data=AAAA-MM-DD&forecast=forecast{0|24|48|72|96|120}",
        "natureza": ("concentração modelada/previsão por município (não é estação de "
                     "monitoramento em Guaratinguetá)"),
        "snapshot_atual": snapshot,
        "historico_snapshots": historico,
        "historico_longo": {
            "status": "lacuna_parcial",
            "motivo": ("Série histórica municipal antiga só em zips anuais 2000–2019 "
                       "(~180 MB/ano) no dataserver; recortes atuais pelo portal de "
                       "downloads (envio por e-mail)."),
            "rota": "https://dataserver-coids.inpe.br/queimadas/queimadas/sisam/ e "
                    "https://data.inpe.br/queimadas/sisam/downloads",
        },
        "coletado_em": agora_iso(),
    }


# ---------------------------------------------------------------- BDC
COLECOES_CHAVE = [
    "S2-16D-2", "LANDSAT-16D-1", "CBERS4-WFI-16D-2", "CBERS-WFI-8D-1",
    "mosaic-landsat-sp-6m-1", "mosaic-s2-brazil-3m-1",
    "prec_merge_daily-1", "samet_daily-1", "topodata-1", "EtaCCDay_CMIP5-1",
]


def coletar_bdc():
    base = "https://data.inpe.br/bdc/stac/v1"
    cols = baixar_json(base + "/collections", timeout=120).get("collections", [])
    por_id = {c["id"]: c for c in cols}
    itens = {}
    for cid in COLECOES_CHAVE:
        corpo = json.dumps({
            "collections": [cid], "bbox": BBOX, "limit": 1,
            "sortby": [{"field": "properties.datetime", "direction": "desc"}],
        }).encode()
        _, _, d = baixar(base + "/search", timeout=120, dados=corpo,
                         tipo="application/json")
        j = json.loads(d.decode("utf-8"))
        feats = j.get("features", [])
        c = por_id.get(cid, {})
        itens[cid] = {
            "titulo": c.get("title"),
            "extent_temporal": (c.get("extent", {}).get("temporal", {})
                                .get("interval")),
            "itens_intersectam_bbox": j.get("context", {}).get("matched"),
            "item_mais_recente": ({"id": feats[0]["id"],
                                   "datetime": feats[0]["properties"].get("datetime"),
                                   "assets": sorted(feats[0].get("assets", {}).keys())}
                                  if feats else None),
        }
    return {
        "status": "ok",
        "fonte": "INPE/Brazil Data Cube — STAC",
        "stac": base + "/",
        "total_colecoes_catalogo": len(cols),
        "colecoes_relevantes_municipio": itens,
        "uso": ("Cubos de imagem (Sentinel-2 10 m, Landsat 30 m, CBERS-4 WFI 64 m, "
                "16 dias) e grades MERGE/SAMeT/TOPODATA cobrem o município; valores "
                "por pixel exigem leitura de GeoTIFF (fora da stdlib) — este bloco "
                "cataloga o que existe e a data mais recente."),
        "ressalvas": [
            "Busca STAC anônima na coleta; download de assets pode exigir token "
            "pessoal BDC (BDC_ACCESS_KEY) — verificar ao integrar.",
            "datetime do item é o início da janela do cubo (16 dias).",
        ],
        "coletado_em": agora_iso(),
    }


# ---------------------------------------------------------------- CPTEC
TEMPO = {"pn": "parcialmente nublado", "c": "chuva", "cl": "céu claro",
         "n": "nublado", "e": "encoberto", "ps": "predomínio de sol",
         "ch": "chuvoso", "t": "tempestade", "pp": "possibilidade de pancadas",
         "pc": "pancadas de chuva", "ec": "encoberto com chuvas isoladas",
         "ci": "chuvas isoladas", "nv": "nevoeiro", "cv": "chuvisco",
         "in": "instável", "nd": "não definido"}


def previsao_xml(url):
    _, _, d = baixar(url, timeout=60)
    raiz = ET.fromstring(d)
    dias, vistos = [], set()
    for p in raiz.findall("previsao"):
        dia = (p.findtext("dia") or "").strip()
        if dia in vistos:
            continue
        vistos.add(dia)
        tempo = (p.findtext("tempo") or "").strip()
        dias.append({
            "dia": dia, "tempo_codigo": tempo,
            "tempo": TEMPO.get(tempo),
            "maxima_c": _num(p.findtext("maxima")),
            "minima_c": _num(p.findtext("minima")),
            "iuv": _num(p.findtext("iuv")),
        })
    return {"atualizacao": (raiz.findtext("atualizacao") or "").strip(),
            "dias": sorted(dias, key=lambda x: x["dia"])}


def _num(v):
    try:
        f = float(str(v).strip())
        return int(f) if f == int(f) else f
    except Exception:
        return None


def coletar_cptec():
    cid = 2238  # Guaratinguetá no serviço XML do CPTEC (listaCidades)
    base = "https://servicos.cptec.inpe.br/XML"
    return {
        "status": "ok",
        "fonte": "INPE/CPTEC — serviço XML de previsão por cidade",
        "cidade_id_cptec": cid,
        "previsao_4dias": previsao_xml(f"{base}/cidade/{cid}/previsao.xml"),
        "previsao_7dias": previsao_xml(f"{base}/cidade/7dias/{cid}/previsao.xml"),
        "previsao_estendida": previsao_xml(f"{base}/cidade/{cid}/estendida.xml"),
        "modelos_numericos": {
            "catalogo": [
                {"modelo": "BAM", "tipo": "global", "resolucao_km": 20,
                 "horizonte_dias": 11},
                {"modelo": "Eta", "tipo": "regional", "resolucao_km": 8,
                 "horizonte_dias": 11},
                {"modelo": "Eta", "tipo": "regional", "resolucao_km": 40,
                 "horizonte_dias": 11},
                {"modelo": "WRF", "tipo": "regional", "resolucao_km": 7,
                 "horizonte_dias": 7},
                {"modelo": "BRAMS", "tipo": "regional", "resolucao_km": 8,
                 "horizonte_dias": 7},
            ],
            "grades_brutas": "https://ftp.cptec.inpe.br/modelos/tempo/ (GRIB/NetCDF; "
                             "extração municipal fora da stdlib)",
        },
        "subsazonal": {
            "modelo": "BAM-1.2 (~100 km, conjunto de 11 membros)",
            "produtos": "semanas 1–4 / quinzenas / 21 e 30 dias (precipitação, T2m etc.)",
            "atualizacao": "quartas e domingos",
            "portal": "https://subsazonal.cptec.inpe.br/",
            "dados": "https://dataserver.cptec.inpe.br/dataserver_subsaz/",
            "recorte_municipal": "não extraído (grade ~100 km; mapas/dados brutos na rota)",
        },
        "sazonal": {
            "produto": ("Previsão climática trimestral probabilística (tercis) "
                        "multimodelo CPTEC/INPE + INMET + FUNCEME, reunião mensal"),
            "portal": "https://sazonal.cptec.inpe.br/",
            "nota_tecnica": "https://ftp1.cptec.inpe.br/clima/nota_tecnica/",
            "recorte_municipal": "não extraído (mapas probabilísticos regionais; sem API municipal)",
        },
        "ressalvas": [
            "Previsão por cidade é produto pontual do CPTEC; IUV vem 0.0 no XML atual.",
            "estendida.xml pode repetir dias — coletor deduplica por data.",
        ],
        "coletado_em": agora_iso(),
    }


# ---------------------------------------------------------------- principal
COLETORES = {
    "prodes": lambda ant, args: coletar_prodes(),
    "deter": lambda ant, args: coletar_deter(),
    "bdqueimadas": lambda ant, args: coletar_bdqueimadas(ant, args.meses_queimadas),
    "sisam": lambda ant, args: coletar_sisam(ant),
    "brazil_data_cube": lambda ant, args: coletar_bdc(),
    "cptec": lambda ant, args: coletar_cptec(),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--saida", default=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "inpe.json"))
    ap.add_argument("--meses-queimadas", type=int, default=3,
                    help="meses de focos a (re)baixar; mensal=3, carga inicial=36")
    ap.add_argument("--blocos", default=",".join(COLETORES),
                    help="lista separada por vírgula")
    args = ap.parse_args()

    anterior = {}
    if os.path.exists(args.saida):
        try:
            with open(args.saida, encoding="utf-8") as f:
                anterior = json.load(f)
        except Exception as e:
            print(f"aviso: inpe.json anterior ilegível ({e}); começando do zero",
                  file=sys.stderr)

    resultado = {k: v for k, v in anterior.items() if k != "meta"}
    cobertura = {}

    def gravar():
        for nome in COLETORES:
            cobertura.setdefault(nome, (resultado.get(nome) or {}).get("status", "ausente"))
        resultado["meta"] = {
            "fonte": "INPE (PRODES/DETER/BDQueimadas/SISAM/Brazil Data Cube) e CPTEC/INPE",
            "municipio": MUNICIPIO,
            "bbox_municipio": BBOX,
            "periodo": ("PRODES série anual completa da camada; focos BDQueimadas "
                        "série mensal acumulada; SISAM/CPTEC snapshot da coleta"),
            "gerado_em": agora_iso(),
            "versao_ferramenta": VERSAO,
            "coletor": "coletor_inpe.py (stdlib/urllib, mensal)",
            "cobertura": dict(cobertura),
            "ressalvas": [
                "Nenhum número estimado pelo coletor: lacunas estão declaradas nos blocos.",
                "DETER não cobre Mata Atlântica; área queimada municipal e risco de fogo "
                "municipal diário não têm recorte público simples (ver rotas nos blocos).",
                "SISAM é concentração modelada, não medição local.",
            ],
        }
        ordenado = {"meta": resultado["meta"]}
        for nome in COLETORES:
            if nome in resultado:
                ordenado[nome] = resultado[nome]
        # v1.8: gravação comum (atômica + monotonicidade), também nas
        # gravações parciais por bloco.
        gravar_json(args.saida, ordenado)

    for nome in [b.strip() for b in args.blocos.split(",") if b.strip()]:
        print(f"[{nome}] coletando...", flush=True)
        try:
            resultado[nome] = COLETORES[nome](anterior.get(nome), args)
            cobertura[nome] = resultado[nome].get("status", "ok")
            print(f"[{nome}] {cobertura[nome]}", flush=True)
        except Exception as e:
            cobertura[nome] = f"erro: {type(e).__name__}: {e}"
            print(f"[{nome}] ERRO {e} — mantendo bloco anterior", file=sys.stderr)
            if anterior.get(nome):
                resultado[nome] = anterior[nome]
                resultado[nome]["_erro_ultima_coleta"] = {
                    "quando": agora_iso(), "erro": f"{type(e).__name__}: {e}"}
            else:
                resultado[nome] = {"status": "erro_sem_dado_anterior",
                                   "erro": f"{type(e).__name__}: {e}"}
        gravar()  # parcial: nunca esperar todos os blocos

    gravar()
    print(f"gravado {args.saida} ({os.path.getsize(args.saida)} bytes)")
    print(json.dumps(cobertura, ensure_ascii=False, indent=1))
    ok = [n for n, s in cobertura.items()
          if not str(s).startswith(("erro", "ausente"))]
    if not ok:
        raise RuntimeError(f"inpe: nenhum bloco coletado: {cobertura}")
    # Retorno dict padrão de executar_fontes (antes: int 0, quebrava
    # mensal.py). Bloco com erro mantendo o anterior conta descartado.
    return {"detalhe": "inpe: " + ", ".join(
                f"{n}={s}" for n, s in sorted(cobertura.items())),
            "novos": 0, "atualizados": len(ok),
            "descartados": len(cobertura) - len(ok)}


if __name__ == "__main__":
    _r = main()
    sys.exit(0 if isinstance(_r, dict) else (_r or 0))
