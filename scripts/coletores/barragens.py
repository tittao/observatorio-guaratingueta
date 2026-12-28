#!/usr/bin/env python3
"""Coletor mensal SNISB/ANA - barragens de Guaratinguetá-SP.

Fonte oficial (dados abertos ANA/SNIRH, ArcGIS REST):
- Conjunto ArcGIS item 24d0145e38c545889fd5dd8d7aeaef32
  ("Sistema Nacional de Informações sobre Segurança de Barragens -
  Barragens Cadastradas"), cuja URL de serviço é o FeatureServer
  IG/SNISB. Esse serviço, porém, está defasado: em 28/12/2026 ele
  trazia 5 barragens do município (sem a Barragem Piagui, cadastrada
  em 16/12/2026). O serviço SNISB/Barragens_SNISB do portal1.snirh,
  da mesma base ANA, traz as 6 e o campo BAR_DT_ATUALIZACAO; é ele
  a fonte primária aqui, com conferência cruzada de contagem no
  serviço do conjunto.
- NUNCA baixa NM_EMPREENDEDOR/TIPO_EMPREENDEDOR: nome de
  empreendedor (pessoa física ou não) não entra no JSON.

Uso: python3 coletor_barragens.py [--saida barragens.json]
Somente biblioteca padrão.
"""
import argparse
import datetime
import json
import sys
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import VERSAO, gravar_json  # noqa: E402

UA = {"User-Agent": "ObservatorioGuaratingueta/1.8 (coletor SNISB; contato via repositorio)"}
SERVICO_PRIMARIO = "https://portal1.snirh.gov.br/server/rest/services/SNISB/Barragens_SNISB/MapServer/0"
SERVICO_CONJUNTO = "https://www.snirh.gov.br/arcgis/rest/services/IG/SNISB/FeatureServer/0"
ITEM_ARCGIS = "24d0145e38c545889fd5dd8d7aeaef32"
MUNICIPIO, UF = "GUARATINGUETÁ", "SP"

# Campos pedidos explicitamente; empreendedor fica fora de propósito.
CAMPOS = [
    "BAR_CD_SNISB", "BAR_CD_BAR_ENT_FISCALIZADORA", "BAR_NM_NOME",
    "BAR_NM_SECUNDARIO", "BAR_NU_ALT_MAX_BASE_FUNDACAO",
    "BAR_NU_ALT_MAX_NIVEL_TERRENO", "BAR_DT_CADASTRO", "TIPO_MATERIAL",
    "USO_PRINCIPAL", "USO_COMPLEMENTAR", "BAR_DS_CLASSE",
    "BAR_NU_LATITUDE", "BAR_NU_LONGITUDE", "NIVEL_PERIGO",
    "REGULADA_PELO_PNSB", "ING_SG_UFMUNICIPIO", "ING_NM_MUNICIPIO",
    "FASE_DE_VIDA", "ORG_NM_ORGANIZACAO", "ING_NM_TRECHO",
    "ING_NM_CORPOHIDRICO", "DOMINIO_CURSO_DAGUA", "POSSUI_PAE",
    "BAR_NU_CAP_TOTAL_RESERV", "POSSUI_PLANO_SEGURANCA",
    "INS_DT_INSPECAO", "TP_INSPECAO", "CATEGORIA_RISCO",
    "DANO_POTENCIAL", "POSSUI_REVISAO_PERIODICA", "BARRAGEM_AUTUADA",
    "COMPLETUDE", "BAR_DT_ATUALIZACAO", "AREA_INUNDADA",
    "COMPRIMENTO_COROAMENTO", "DATA_ULT_FISCALIZACAO",
]


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def consultar(servico, campos):
    params = {
        "where": f"UPPER(ING_NM_MUNICIPIO) LIKE '%GUARATINGUET%' AND ING_SG_UFMUNICIPIO='{UF}'",
        "outFields": ",".join(campos),
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "geojson",
    }
    return get_json(servico + "/query?" + urllib.parse.urlencode(params))


def data_iso(ms):
    if ms is None:
        return None
    return datetime.datetime.fromtimestamp(
        ms / 1000, datetime.timezone.utc).date().isoformat()


def limpar(v):
    if isinstance(v, str):
        v = v.strip()
        return v or None
    if isinstance(v, float):
        return round(v, 6)
    return v


def flag_anomalia(barragem):
    """Anomalia de cadastro SNISB (v1.8): capacidade e área inundada
    vêm sem unidade do serviço; quando a razão área/capacidade é
    extrema frente às demais do município (Fazenda São Francisco,
    código 34506: 149,35 / 0,037 ≈ 4.036, contra ≤~80 nas outras com
    os dois campos), o par é incompatível como está — provável erro
    de cadastro/unidade na fonte. O valor bruto é mantido e a
    anomalia é flaggeada, nunca "corrigida" por chute."""
    cap = barragem.get("capacidade_total_reservatorio_valor_fonte")
    area = barragem.get("area_inundada_valor_fonte")
    if isinstance(cap, (int, float)) and isinstance(area, (int, float)) \
            and cap > 0 and area > 0 and area / cap > 1000:
        return {
            "anomalia_cadastro": True,
            "anomalia_detalhe": (
                f"capacidade {cap} x área inundada {area} (valores "
                f"brutos da fonte, sem unidade exposta; razão "
                f"área/capacidade ≈ {area / cap:,.0f}, extrema frente "
                "às demais barragens do município): provável erro de "
                "cadastro/unidade no SNISB — não usar o par em conta "
                "sem confirmar unidade e valor com a fonte"),
        }
    return {"anomalia_cadastro": False, "anomalia_detalhe": None}


def montar():
    dados = consultar(SERVICO_PRIMARIO, CAMPOS)
    feats = dados.get("features", [])
    if not feats:
        raise RuntimeError("SNISB: nenhuma barragem retornada para Guaratinguetá/SP")

    # Conferência cruzada (contagem) no serviço do conjunto ArcGIS.
    try:
        cruz = consultar(SERVICO_CONJUNTO, ["BAR_CD_SNISB", "BAR_NM_NOME"])
        n_cruz = len(cruz.get("features", []))
        codigos_cruz = sorted(
            f["properties"]["BAR_CD_SNISB"] for f in cruz.get("features", []))
    except Exception as e:  # conferência é acessória
        n_cruz, codigos_cruz = None, f"falhou: {e}"

    barragens = []
    for f in feats:
        p = {k: limpar(v) for k, v in f["properties"].items()}
        geom = (f.get("geometry") or {}).get("coordinates") or [None, None]
        barragens.append({
            "codigo_snisb": p.get("BAR_CD_SNISB"),
            "codigo_fiscalizadora": p.get("BAR_CD_BAR_ENT_FISCALIZADORA"),
            "nome": p.get("BAR_NM_NOME"),
            "nome_secundario": p.get("BAR_NM_SECUNDARIO"),
            "uso_principal": p.get("USO_PRINCIPAL"),
            "uso_complementar": p.get("USO_COMPLEMENTAR"),
            "categoria_risco_cri": p.get("CATEGORIA_RISCO"),
            "dano_potencial_dpa": p.get("DANO_POTENCIAL"),
            "classe": p.get("BAR_DS_CLASSE"),
            "nivel_perigo": p.get("NIVEL_PERIGO"),
            "completude_dados": p.get("COMPLETUDE"),
            "regulada_pela_pnsb": p.get("REGULADA_PELO_PNSB"),
            "fase_de_vida": p.get("FASE_DE_VIDA"),
            "orgao_fiscalizador": p.get("ORG_NM_ORGANIZACAO"),
            "curso_dagua": p.get("ING_NM_CORPOHIDRICO") or p.get("ING_NM_TRECHO"),
            "trecho": p.get("ING_NM_TRECHO"),
            "dominio_curso_dagua": p.get("DOMINIO_CURSO_DAGUA"),
            "tipo_material": p.get("TIPO_MATERIAL"),
            "altura_max_nivel_terreno_m": p.get("BAR_NU_ALT_MAX_NIVEL_TERRENO"),
            "altura_max_base_fundacao_m": p.get("BAR_NU_ALT_MAX_BASE_FUNDACAO"),
            "comprimento_coroamento_m": p.get("COMPRIMENTO_COROAMENTO"),
            "capacidade_total_reservatorio_valor_fonte": p.get("BAR_NU_CAP_TOTAL_RESERV"),
            "area_inundada_valor_fonte": p.get("AREA_INUNDADA"),
            "possui_plano_seguranca": p.get("POSSUI_PLANO_SEGURANCA"),
            "possui_pae": p.get("POSSUI_PAE"),
            "possui_revisao_periodica": p.get("POSSUI_REVISAO_PERIODICA"),
            "barragem_autuada": p.get("BARRAGEM_AUTUADA"),
            "data_ultima_inspecao": data_iso(p.get("INS_DT_INSPECAO")),
            "tipo_inspecao": p.get("TP_INSPECAO"),
            "data_ultima_fiscalizacao": data_iso(p.get("DATA_ULT_FISCALIZACAO")),
            "coordenadas": {
                "latitude": p.get("BAR_NU_LATITUDE") if p.get("BAR_NU_LATITUDE") is not None else geom[1],
                "longitude": p.get("BAR_NU_LONGITUDE") if p.get("BAR_NU_LONGITUDE") is not None else geom[0],
                "sistema": "EPSG:4326 (WGS84), geometria do serviço ArcGIS",
            },
            "data_cadastro": data_iso(p.get("BAR_DT_CADASTRO")),
            "data_atualizacao": data_iso(p.get("BAR_DT_ATUALIZACAO")),
        })
    for b in barragens:
        b.update(flag_anomalia(b))
    barragens.sort(key=lambda b: (b["nome"] or "", b["codigo_snisb"] or 0))

    atualizacoes = [b["data_atualizacao"] for b in barragens if b["data_atualizacao"]]
    hoje = datetime.datetime.now(datetime.timezone.utc)
    return {
        "meta": {
            "fonte": ("SNISB - Sistema Nacional de Informações sobre Segurança de "
                      "Barragens (ANA), dados abertos SNIRH via ArcGIS REST "
                      f"{SERVICO_PRIMARIO}; conjunto ArcGIS item {ITEM_ARCGIS}"),
            "periodo": ("cadastro vivo do SNISB; atualização mais recente entre as "
                        f"barragens do município: {max(atualizacoes) if atualizacoes else 'sem data'}"),
            "gerado_em": hoje.isoformat(timespec="seconds"),
            "versao_ferramenta": VERSAO,
            "municipio": "Guaratinguetá",
            "uf": UF,
            "codigo_ibge": 3518404,
            "cobertura": {
                "barragens_no_municipio": len(barragens),
                "conferencia_servico_do_conjunto": {
                    "servico": SERVICO_CONJUNTO,
                    "barragens_retornadas": n_cruz,
                    "codigos_snisb": codigos_cruz,
                    "nota": ("serviço do conjunto defasado em relação ao portal1 "
                             "na coleta de 28/12/2026 (5 x 6, sem a Barragem "
                             "Piagui); prevalece o portal1, mesma base ANA"),
                },
            },
            "ressalvas": [
                "Nome de empreendedor não é coletado nem publicado (campo NM_EMPREENDEDOR fora da consulta).",
                "CRI = categoria de risco; DPA = dano potencial associado (classificação do fiscalizador no SNISB). 'Não Classificado' é o valor da fonte, não ausência de risco.",
                "Capacidade do reservatório e área inundada vão como valor bruto da fonte: o serviço ArcGIS não expõe a unidade desses campos (não afirmar hm³/ha sem o dicionário do SNISB).",
                "Completude 'mínima/baixa' indica cadastro pobre (altura, inspeção e PAE frequentemente vazios); vazio na fonte vira null aqui, nunca zero.",
                "Nenhuma das barragens consta como regulada pela PNSB ('Não' ou 'Não Classificada'); plano de segurança consta 'Não' para todas na fonte.",
                "Barragem dos Mottas, citada localmente, consta no SNISB com município Aparecida/SP e por isso não entra nesta lista de Guaratinguetá.",
                "Anomalia de cadastro flaggeada em anomalia_cadastro/anomalia_detalhe (ex.: Fazenda São Francisco 34506, capacidade 0,037 x área 149,35 sem unidade): valor bruto mantido, par não deve entrar em conta sem confirmação da fonte.",
            ],
        },
        "resumo": {
            "total": len(barragens),
            "por_categoria_risco_cri": dict(Counter(b["categoria_risco_cri"] for b in barragens)),
            "por_dano_potencial_dpa": dict(Counter(b["dano_potencial_dpa"] for b in barragens)),
            "por_uso_principal": dict(Counter(b["uso_principal"] for b in barragens)),
            "por_completude": dict(Counter(b["completude_dados"] for b in barragens)),
            "com_anomalia_cadastro": sum(1 for b in barragens
                                         if b["anomalia_cadastro"]),
        },
        "barragens": barragens,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default=str(Path(__file__).resolve().parents[2] / "data" / "barragens.json"))
    args = ap.parse_args()
    saida = montar()
    # v1.8: gravação comum + retorno dict padrão de executar_fontes.
    gravou = gravar_json(args.saida, saida)
    print(f"{args.saida}: {saida['resumo']['total']} barragens "
          f"(mudou: {gravou})")
    for b in saida["barragens"]:
        print(f"  {b['codigo_snisb']} {b['nome']} | {b['uso_principal']} | "
              f"CRI {b['categoria_risco_cri']} | DPA {b['dano_potencial_dpa']} | "
              f"completude {b['completude_dados']} | atual. {b['data_atualizacao']}")
    return {"detalhe": f"barragens SNISB: {saida['resumo']['total']} no "
                       f"município, {saida['resumo']['com_anomalia_cadastro']} "
                       "com anomalia de cadastro flaggeada",
            "novos": 0, "atualizados": 1 if gravou else 0,
            "descartados": 0}


if __name__ == "__main__":
    _r = main()
    sys.exit(0 if isinstance(_r, dict) else (_r or 0))
