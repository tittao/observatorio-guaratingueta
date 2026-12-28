#!/usr/bin/env python3
"""Coletor mensal — internet/telefonia de Guaratinguetá-SP (IBGE 3518404).

Fontes oficiais (dados abertos ANATEL + SIDRA/IBGE), só stdlib.
Os ZIPs da ANATEL têm de 0,3 a 3,3 GB: o coletor lê o diretório central
por HTTP Range e baixa apenas o membro CSV necessário de cada ZIP.

Uso:
    python3 coletor_internet.py [--saida internet.json] [--qoe]

--qoe inclui as medidas de velocidade móvel (RQUAL/IND4): arquivo único
de ~938 MB comprimidos, filtrado em fluxo; só agregados são gravados
(nenhum ponto individual/lat-long). Sem --qoe, a seção
`velocidade_movel_medida` já existente no JSON de saída é preservada.

Cadência sugerida: mensal. Cobertura móvel é trimestral na fonte
(predição Mosaico); acessos/densidade são mensais com ~2 meses de defasagem;
IBC é anual; Censo 2022 é fixo.
"""
import argparse
import collections
import csv
import io
import json
import re
import statistics
import struct
import sys
import urllib.parse
import urllib.request
import zlib
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import VERSAO, gravar_json, quantil_tipo7  # noqa: E402

IBGE = "3518404"
UA = {"User-Agent": "ObservatorioGuaratingueta-coletor/1.0"}

URL_COBERTURA = "https://www.anatel.gov.br/dadosabertos/paineis_de_dados/infraestrutura/cobertura_movel.zip"
URL_BLF = "https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_banda_larga_fixa.zip"
URL_MOVEL = "https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_telefonia_movel.zip"
URL_IBC = "https://www.anatel.gov.br/dadosabertos/paineis_de_dados/meu_municipio/ibc.zip"
URL_QOE = "https://www.anatel.gov.br/dadosabertos/paineis_de_dados/qualidade/medidas_qoe_smp.zip"


# ---------------------------------------------------------------- ZIP remoto
def zip_entries(url):
    """Diretório central de um ZIP remoto via Range (sem baixar o arquivo)."""
    req = urllib.request.Request(url, method="HEAD", headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        size = int(r.headers["Content-Length"])
        last_modified = r.headers.get("Last-Modified")
    tail = min(size, 4_000_000)
    start = size - tail
    req = urllib.request.Request(url, headers={**UA, "Range": f"bytes={start}-{size - 1}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    idx = data.rfind(b"PK\x05\x06")
    if idx < 0:
        raise RuntimeError(f"EOCD não encontrado em {url}")
    _, _, _, _, _, cd_size, cd_off, _ = struct.unpack("<IHHHHIIH", data[idx:idx + 22])
    if cd_off >= start:
        cd = data[cd_off - start:cd_off - start + cd_size]
    else:
        req = urllib.request.Request(
            url, headers={**UA, "Range": f"bytes={cd_off}-{cd_off + cd_size - 1}"})
        with urllib.request.urlopen(req, timeout=120) as r:
            cd = r.read()
    entries, pos = {}, 0
    while pos < len(cd):
        f = struct.unpack("<IHHHHHHIIIHHHHHII", cd[pos:pos + 46])
        nlen, elen, clen = f[10], f[11], f[12]
        name = cd[pos + 46:pos + 46 + nlen].decode("utf-8", errors="replace")
        entries[name] = {"method": f[4], "comp": f[8], "uncomp": f[9], "off": f[16]}
        pos += 46 + nlen + elen + clen
    return entries, {"bytes": size, "last_modified": last_modified}


def zip_member_text(url, name, entries):
    """Baixa (Range) e descompacta um membro do ZIP; devolve o texto."""
    e = entries[name]
    req = urllib.request.Request(url, headers={**UA, "Range": f"bytes={e['off']}-{e['off'] + 29}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        lh = r.read()
    nlen, elen = struct.unpack("<HH", lh[26:30])
    ds = e["off"] + 30 + nlen + elen
    req = urllib.request.Request(
        url, headers={**UA, "Range": f"bytes={ds}-{ds + e['comp'] - 1}"})
    decomp = zlib.decompressobj(-15) if e["method"] == 8 else None
    chunks = []
    with urllib.request.urlopen(req, timeout=300) as r:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            chunks.append(decomp.decompress(chunk) if decomp else chunk)
    if decomp:
        chunks.append(decomp.flush())
    return b"".join(chunks).decode("utf-8-sig", errors="replace")


def rows_csv(text):
    return list(csv.DictReader(io.StringIO(text), delimiter=";"))


def num(s):
    s = (s or "").strip()
    return float(s.replace(",", ".")) if s else None


def pct(fracao):
    return round(fracao * 100, 2) if fracao is not None else None


# ------------------------------------------------------------------ cobertura
def cobertura():
    entries, info = zip_entries(URL_COBERTURA)
    meses = sorted(
        m.group(1) for name in entries
        if (m := re.fullmatch(r"Cobertura_(\d{4}_\d{2})_Municipios\.csv", name)))
    if not meses:
        raise RuntimeError("nenhum Cobertura_*_Municipios.csv no ZIP")
    atual = meses[-1]
    ano_ant = f"{int(atual[:4]) - 1}_{atual[5:]}"

    def carrega(mes):
        return rows_csv(zip_member_text(
            URL_COBERTURA, f"Cobertura_{mes}_Municipios.csv", entries))

    def resumo(rows):
        guara = [r for r in rows if r["Código Município"] == IBGE]
        base = next(r for r in guara if r["Operadora"] == "Todas")
        por_tec, por_op = {}, {}
        for r in guara:
            item = {
                "pct_area_coberta": pct(num(r["% área coberta"])),
                "pct_moradores_cobertos": pct(num(r["% moradores cobertos"])),
                "pct_domicilios_cobertos": pct(num(r["% domicilios cobertos"])),
            }
            if r["Operadora"] == "Todas":
                moradores = int(base["Moradores"])
                item["moradores_sem_cobertura_estimada"] = round(
                    moradores * (1 - num(r["% moradores cobertos"])))
                por_tec[r["Tecnologia"]] = item
            elif (num(r["% moradores cobertos"]) or 0) > 0:
                por_op.setdefault(r["Tecnologia"], {})[r["Operadora"]] = item
        comparativo = {}
        for rotulo, uf in (("SP", "SP"), ("Brasil", None)):
            comparativo[rotulo] = {}
            for tec in ("Todas", "4G", "5G", "4G5G"):
                sel = [r for r in rows if r["Operadora"] == "Todas"
                       and r["Tecnologia"] == tec
                       and (uf is None or r["UF"] == uf)
                       and num(r["% moradores cobertos"]) is not None]
                mor = sum(int(r["Moradores"]) for r in sel)
                dom = sum(int(r["Domicílios"]) for r in sel)
                area = sum(num(r["Área (km2)"]) for r in sel)
                comparativo[rotulo][tec] = {
                    "pct_moradores_cobertos": round(sum(
                        num(r["% moradores cobertos"]) * int(r["Moradores"])
                        for r in sel) / mor * 100, 2),
                    "pct_domicilios_cobertos": round(sum(
                        num(r["% domicilios cobertos"]) * int(r["Domicílios"])
                        for r in sel) / dom * 100, 2),
                    "pct_area_coberta": round(sum(
                        num(r["% área coberta"]) * num(r["Área (km2)"])
                        for r in sel) / area * 100, 2),
                    "municipios": len(sel),
                }
        return {
            "periodo": base["Período"],
            "base_moradores": int(base["Moradores"]),
            "base_domicilios": int(base["Domicílios"]),
            "area_km2": round(num(base["Área (km2)"]), 2),
            "todas_operadoras_por_tecnologia": por_tec,
            "por_operadora_apenas_com_cobertura": por_op,
            "comparativo_ponderado_calculado_da_mesma_base": comparativo,
        }

    saida = resumo(carrega(atual))
    saida["arquivo"] = f"Cobertura_{atual}_Municipios.csv"
    saida["zip_last_modified"] = info["last_modified"]
    if ano_ant in meses:
        ant = resumo(carrega(ano_ant))
        saida["mesmo_mes_ano_anterior"] = {
            "periodo": ant["periodo"],
            "todas_operadoras_por_tecnologia": ant["todas_operadoras_por_tecnologia"],
        }
    return saida


# -------------------------------------------------------------------- acessos
def acessos(url, padrao_membro, densidade_membro, campos):
    entries, info = zip_entries(url)
    candidatos = sorted(n for n in entries if re.fullmatch(padrao_membro, n))
    if not candidatos:
        raise RuntimeError(f"nenhum membro {padrao_membro} em {url}")
    membro = candidatos[-1]
    rows = rows_csv(zip_member_text(url, membro, entries))
    meses = [c for c in rows[0] if re.fullmatch(r"\d{4}-\d{2}", c)] if rows else []
    guara = [r for r in rows if r["Código IBGE Município"] == IBGE]
    mes = meses[-1]

    def total(rs, m):
        return sum(int(r[m]) for r in rs if r[m].strip())

    saida = {
        "arquivo": membro,
        "zip_last_modified": info["last_modified"],
        "periodo": mes,
        "acessos_total": total(guara, mes),
        "serie_meses_do_arquivo": {m: total(guara, m) for m in meses},
    }
    for campo in campos:
        c = collections.Counter()
        for r in guara:
            if r[mes].strip():
                c[r[campo]] += int(r[mes])
        saida[campo] = dict(c.most_common())
    # densidade publicada (acessos/100 habitantes), meses recentes do município
    dens = rows_csv(zip_member_text(url, densidade_membro, entries))
    serie_dens = {}
    for r in dens:
        if r["Código IBGE"] == IBGE and num(r["Densidade"]):
            serie_dens[f"{r['Ano']}-{int(r['Mês']):02d}"] = round(num(r["Densidade"]), 2)
    recentes = dict(sorted(serie_dens.items())[-8:])
    saida["densidade_publicada_acessos_por_100_hab"] = recentes.get(mes)
    saida["densidade_serie_meses_recentes"] = recentes
    return saida, guara, mes


def banda_larga_fixa():
    saida, guara, mes = acessos(
        URL_BLF, r"Acessos_Banda_Larga_Fixa_\d{4}_Colunas\.csv",
        "Densidade_Banda_Larga_Fixa.csv",
        ["Meio de Acesso", "Tecnologia", "Faixa de Velocidade",
         "Tipo de Produto", "Tipo de Pessoa", "Porte da Prestadora", "Empresa"])
    # velocidade contratada: média e mediana ponderadas pelos acessos
    dist = collections.Counter()
    for r in guara:
        if r[mes].strip():
            dist[num(r["Velocidade"])] += int(r[mes])
    total = sum(dist.values())
    media = sum(v * n for v, n in dist.items()) / total
    acumulado, mediana = 0, None
    for v in sorted(dist):
        acumulado += dist[v]
        if acumulado >= total / 2:
            mediana = v
            break
    saida["velocidade_contratada_mbps"] = {
        "media_ponderada_pelos_acessos": round(media, 1),
        "mediana_ponderada_pelos_acessos": mediana,
        "nota": "velocidade contratada declarada pela prestadora, não medida",
    }
    empresas = saida.pop("Empresa")
    top = dict(list(empresas.items())[:10])
    top["demais_empresas"] = sum(list(empresas.values())[10:])
    saida["Empresa_top10_e_demais"] = top
    saida["n_empresas_com_acessos"] = len(empresas)
    return saida


def telefonia_movel():
    saida, guara, mes = acessos(
        URL_MOVEL, r"Acessos_Telefonia_Movel_\d{4}_\dS_Colunas\.csv",
        "Densidade_Telefonia_Movel.csv",
        ["Tecnologia Geração", "Modalidade de Cobrança", "Tipo de Produto",
         "Tipo de Pessoa", "Empresa"])
    # numerador da densidade móvel exclui M2M e ponto de serviço (conferido:
    # (voz+dados+dados+voz)/densidade = mesma população da densidade fixa)
    pessoal = sum(n for prod, n in saida["Tipo de Produto"].items()
                  if prod in ("VOZ+DADOS", "DADOS", "VOZ"))
    saida["acessos_pessoais_sem_m2m_e_ponto_de_servico"] = pessoal
    return saida


# ------------------------------------------------------------------------ IBC
def ibc():
    entries, info = zip_entries(URL_IBC)
    rows = rows_csv(zip_member_text(
        URL_IBC, "IBC_municipios_indicadores_originais.csv", entries))
    guara = [r for r in rows if r["Código Município"] == IBGE]
    serie = {}
    for r in sorted(guara, key=lambda r: r["Ano"]):
        serie[r["Ano"]] = {k: num(v) for k, v in r.items()
                           if k not in ("Ano", "Código Município", "Município", "UF")}
    return {"zip_last_modified": info["last_modified"],
            "indicadores_originais_por_ano": serie}


# ----------------------------------------------------------------- Censo 2022
def censo2022():
    base = "https://servicodados.ibge.gov.br/api/v3/agregados/9942/periodos/2022/variaveis/382"
    qs = urllib.parse.urlencode({
        "localidades": f"N6[{IBGE}]|N3[35]|N1[1]",
        "classificacao": "2072[77584,77585,77586]|86[95251]|58[95253]"})
    req = urllib.request.Request(f"{base}?{qs}", headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    saida = {}
    for resultado in data[0]["resultados"]:
        categoria = list(resultado["classificacoes"][0]["categoria"].values())[0]
        for serie in resultado["series"]:
            nome = serie["localidade"]["nome"]
            saida.setdefault(nome, {})[categoria] = int(serie["serie"]["2022"])
    for nome, valores in saida.items():
        if valores.get("Total"):
            valores["pct_moradores_com_conexao_domiciliar"] = round(
                valores["Sim"] / valores["Total"] * 100, 2)
    return saida


# ------------------------------------------------------- velocidade móvel QoE
def velocidade_movel_qoe():
    """Fluxo do arquivo único (~938 MB); agrega só Guaratinguetá."""
    entries, info = zip_entries(URL_QOE)
    e = entries["Dados_QoE.csv"]
    req = urllib.request.Request(URL_QOE, headers={**UA, "Range": f"bytes={e['off']}-{e['off'] + 29}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        lh = r.read()
    nlen, elen = struct.unpack("<HH", lh[26:30])
    ds = e["off"] + 30 + nlen + elen
    req = urllib.request.Request(URL_QOE, headers={**UA, "Range": f"bytes={ds}-"})
    decomp = zlib.decompressobj(-15)
    buf, linhas, total = b"", [], 0
    marcador = f";{IBGE};".encode()
    with urllib.request.urlopen(req, timeout=600) as r:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            buf += decomp.decompress(chunk)
            partes = buf.split(b"\n")
            buf = partes.pop()
            for linha in partes:
                total += 1
                if marcador in linha:
                    linhas.append(linha.decode("utf-8", errors="replace"))
    grupos = collections.defaultdict(lambda: {"down": [], "up": []})
    periodos = collections.Counter()
    for row in csv.reader(io.StringIO("\n".join(linhas)), delimiter=";"):
        if len(row) < 12:
            continue
        periodos[row[1]] += 1
        for chave in (("todas", "todas"), (row[7], "todas"),
                      ("todas", row[3]), (row[7], row[3])):
            try:
                grupos[chave]["down"].append(float(row[10]))
                grupos[chave]["up"].append(float(row[11]))
            except ValueError:
                pass

    def stats(v):
        # Quantil tipo 7 padronizado (comum.quantil_tipo7) — antes era
        # v[int(n*p)], estimador diferente do resto do repositório.
        if not v:
            return {"n_medicoes": 0, "mediana_mbps": None,
                    "media_mbps": None, "p10_mbps": None, "p90_mbps": None,
                    "metodo_quantil": "tipo 7 (interpolação linear)"}
        return {"n_medicoes": len(v),
                "mediana_mbps": round(quantil_tipo7(v, 50), 2),
                "media_mbps": round(statistics.fmean(v), 2),
                "p10_mbps": round(quantil_tipo7(v, 10), 2),
                "p90_mbps": round(quantil_tipo7(v, 90), 2),
                "metodo_quantil": "tipo 7 (interpolação linear)"}

    return {
        "zip_last_modified": info["last_modified"],
        "periodos_mm_aaaa": dict(sorted(periodos.items())),
        "medicoes_no_municipio": len(linhas),
        "linhas_no_arquivo_nacional": total,
        "por_tecnologia_e_prestadora": {
            f"{tec}|{prest}": {"download": stats(g["down"]),
                               "upload": stats(g["up"])}
            for (tec, prest), g in sorted(grupos.items())},
    }


# ----------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--saida", default=str(__import__("pathlib").Path(__file__).resolve().parents[2] / "data" / "internet.json"))
    ap.add_argument("--qoe", action="store_true",
                    help="incluir medidas QoE de velocidade móvel (~938 MB)")
    args = ap.parse_args()

    anterior = {}
    try:
        with open(args.saida, encoding="utf-8") as f:
            anterior = json.load(f)
    except (OSError, ValueError):
        pass

    cob = cobertura()
    blf = banda_larga_fixa()
    mov = telefonia_movel()
    indice = ibc()
    censo = censo2022()

    dados = {
        "meta": {
            "municipio": "Guaratinguetá",
            "uf": "SP",
            "codigo_ibge": int(IBGE),
            "fonte": [
                "ANATEL dados abertos — Cobertura Móvel (predição Mosaico): " + URL_COBERTURA,
                "ANATEL dados abertos — Acessos Banda Larga Fixa: " + URL_BLF,
                "ANATEL dados abertos — Acessos Telefonia Móvel: " + URL_MOVEL,
                "ANATEL dados abertos — Índice Brasileiro de Conectividade (IBC): " + URL_IBC,
                "ANATEL dados abertos — Medidas de velocidade móvel QoE/RQUAL IND4: " + URL_QOE,
                "IBGE SIDRA tabela 9942 (Censo Demográfico 2022, amostra): "
                "https://sidra.ibge.gov.br/tabela/9942",
                "Painéis: https://informacoes.anatel.gov.br/paineis/infraestrutura/cobertura-movel",
            ],
            "periodo": {
                "cobertura_movel": cob["periodo"],
                "acessos_banda_larga_fixa": blf["periodo"],
                "acessos_telefonia_movel": mov["periodo"],
                "ibc_ultimo_ano": max(indice["indicadores_originais_por_ano"]),
                "censo": "2022",
            },
            "gerado_em": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
            "versao_ferramenta": VERSAO,
            "cobertura": {
                "cobertura_movel_por_tecnologia_e_operadora":
                    f"capturada ({cob['periodo']}, % área/moradores/domicílios)",
                "comparativo_sp_brasil_cobertura":
                    "calculado da mesma base municipal, ponderado",
                "acessos_telefonia_movel": f"capturados ({mov['periodo']})",
                "acessos_banda_larga_fixa": f"capturados ({blf['periodo']})",
                "velocidade_contratada_fixa": "capturada (média/mediana ponderadas)",
                "velocidade_movel_medida_qoe":
                    "capturada com --qoe; sem a flag, seção anterior preservada",
                "ibc": "capturado (série anual, indicadores originais)",
                "censo2022_conexao_domiciliar": "capturado (SIDRA 9942)",
                "preco_planos_e_qualidade_percebida": "não capturado — lacuna declarada",
                "cobertura_por_setor_bairro": "não capturado — rota declarada nas lacunas",
            },
            "ressalvas": [
                "Cobertura móvel é estimativa por simulação (Mosaico: antenas, "
                "frequências, altura/direção, potência, edificações e relevo), "
                "não medição de sinal; pode não representar a cobertura real.",
                "Desde set/2024 o limiar de predição 4G/5G é -90 dBm (antes "
                "-110 dBm): séries anteriores a essa data não são diretamente "
                "comparáveis.",
                "Base de moradores/domicílios da cobertura é a dos setores do "
                "Censo 2022 (118.044 moradores; 51.098 domicílios), não a "
                "estimativa populacional corrente.",
                "Acessos são contratos/linhas em serviço declarados pelas "
                "prestadoras, não pessoas: um morador pode ter vários acessos "
                "e acessos M2M/ponto de serviço não são uso pessoal.",
                "Densidade publicada = acessos por 100 habitantes (conferido "
                "numericamente contra os acessos do mês); no móvel o "
                "numerador exclui M2M e ponto de serviço (conferido contra a "
                "densidade fixa: mesma população implícita). A série de "
                "densidade da fonte tem meses zerados/ausentes (2023 a "
                "mar/2026 no recorte municipal) — usar só meses conferidos "
                "contra os acessos.",
                "Velocidade fixa é a contratada declarada; velocidade móvel "
                "QoE é medida em aparelhos com o software de aferição "
                "autorizado (amostra de conveniência, maioria automática) e "
                "não equivale ao indicador oficial INF4/IND4 tratado.",
                "IBC mudou de metodologia em 2024 (nova variável, ponderação e "
                "normalização): 2021-2023 e 2024-2025 não formam série "
                "contínua; no arquivo, 'Cobertura área agricultável' muda de "
                "escala (fração em 2024, percentual em 2025).",
                "Censo 2022: conexão domiciliar é do questionário da amostra "
                "(resultados preliminares), moradores em domicílios "
                "particulares permanentes ocupados.",
            ],
            "lacunas": [
                "Preço de planos, qualidade percebida (satisfação) e cobertura "
                "por bairro/setor não estão neste recorte: a base de setores "
                "existe no mesmo ZIP de cobertura (Cobertura_*_Setores.csv) e "
                "é a rota para mapa intraurbano/rural.",
                "Conectividade Significativa/PERT: sem indicador municipal "
                "único publicado além do IBC; o Painel do PERT "
                "(informacoes.anatel.gov.br/paineis/pert) é visual, sem "
                "exportação estruturada localizada em dez/2026.",
                "Velocidade medida da banda larga fixa por município não foi "
                "localizada em base aberta municipal (só contratada); rota: "
                "painel Qualidade/ESAQ da ANATEL.",
            ],
        },
        "cobertura_movel": cob,
        "telefonia_movel_acessos": mov,
        "banda_larga_fixa": blf,
        "indice_brasileiro_de_conectividade": indice,
        "censo2022_conexao_domiciliar": censo,
    }

    if args.qoe:
        dados["velocidade_movel_medida_qoe"] = velocidade_movel_qoe()
    elif "velocidade_movel_medida_qoe" in anterior:
        dados["velocidade_movel_medida_qoe"] = anterior["velocidade_movel_medida_qoe"]
        dados["meta"]["ressalvas"].append(
            "Seção velocidade_movel_medida_qoe preservada da coleta anterior "
            "(rode com --qoe para atualizar).")

    # v1.8: gravação comum + retorno dict padrão de executar_fontes.
    gravou = gravar_json(args.saida, dados)
    detalhe = (f"internet: cobertura {cob['periodo']}, "
               f"BLF {blf['periodo']} ({blf['acessos_total']} acessos), "
               f"móvel {mov['periodo']} ({mov['acessos_total']} acessos)")
    print(f"OK {args.saida}: {detalhe} (mudou: {gravou})", file=sys.stderr)
    return {"detalhe": detalhe, "novos": 0,
            "atualizados": 1 if gravou else 0, "descartados": 0}


if __name__ == "__main__":
    _r = main()
    sys.exit(0 if isinstance(_r, dict) else (_r or 0))
