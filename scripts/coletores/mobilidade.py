#!/usr/bin/env python3
"""Coletor mensal de mobilidade de Guaratinguetá-SP (IBGE 3518404) — Observatório v1.8 Beta.

Somente biblioteca padrão. Baixa das páginas oficiais:
  1. SENATRAN — "Frota por Município e Tipo" (.xlsx) do mês mais recente;
  2. ANP/LPC — resumo semanal de preços médios (.xlsx) mais recente;
  3. ANP dados abertos — vendas anuais por município (.csv): gasolina C,
     etanol hidratado e óleo diesel (litros), filtrando o código IBGE.

Atualiza data/mobilidade.json do repositório: só substitui uma seção quando a
coleta daquela seção devolve dado válido; falhas ficam registradas em
meta.coleta_erros e o dado anterior é preservado. Nunca inventa valor.

Uso:
  python3 coletor_mobilidade.py            # coleta e atualiza mobilidade.json
  python3 coletor_mobilidade.py --self-test  # teste offline dos parsers (sem rede)

Sugestão de agendamento: mensal, dia 5 (SENATRAN publica com ~5 semanas de
defasagem; ANP/LPC é semanal, vendas municipais são anuais).
"""
import argparse
import csv
import io
import json
import re
import sys
import unicodedata
import urllib.request
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import VERSAO, gravar_json  # noqa: E402

IBGE = "3518404"
MUNICIPIO = "guaratingueta"
POPULACAO_2026 = 122100
MALHA_OSM_KM = 1468.5
UA = {"User-Agent": "ObservatorioGuaratingueta/coletor-mobilidade (dados abertos)"}

SENATRAN_PAGINAS = [
    "https://www.gov.br/transportes/pt-br/assuntos/transito/conteudo-Senatran/frota-de-veiculos-{ano}",
]
ANP_LPC_PAGINA = ("https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/"
                  "precos/levantamento-de-precos-de-combustiveis-ultimas-semanas-pesquisadas")
ANP_VENDAS_PAGINA = ("https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
                     "vendas-de-derivados-de-petroleo-e-biocombustiveis")


def norm(texto):
    """Minúsculas, sem acento, espaços colapsados — para casar cabeçalhos/nomes."""
    s = unicodedata.normalize("NFKD", str(texto or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def baixar(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(), resp.geturl()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []  # (href, texto)
        self._href = None
        self._texto = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._texto = []

    def handle_data(self, data):
        if self._href is not None:
            self._texto.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href:
            self.links.append((self._href, "".join(self._texto).strip()))
            self._href = None


def links_da_pagina(url):
    bruto, final = baixar(url)
    parser = Links()
    parser.feed(bruto.decode("utf-8", "replace"))
    from urllib.parse import urljoin
    return [(urljoin(final, href), texto) for href, texto in parser.links]


# ---------------------------------------------------------------- xlsx (stdlib)
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def _coluna(ref):
    """'BC12' -> índice 0-based da coluna."""
    letras = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letras:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def ler_xlsx(bruto):
    """Devolve {nome_da_aba: [[célula, ...], ...]} com números como float."""
    abas = {}
    with zipfile.ZipFile(io.BytesIO(bruto)) as z:
        nomes = set(z.namelist())
        compartilhadas = []
        if "xl/sharedStrings.xml" in nomes:
            raiz = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in raiz.findall("m:si", NS):
                compartilhadas.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
        # mapa rId -> arquivo da aba
        rels = {}
        if "xl/_rels/workbook.xml.rels" in nomes:
            raiz = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
            for rel in raiz:
                rels[rel.get("Id")] = rel.get("Target")
        livro = ET.fromstring(z.read("xl/workbook.xml"))
        for aba in livro.iter(f"{{{NS['m']}}}sheet"):
            nome = aba.get("name")
            alvo = rels.get(aba.get(f"{{{NS['r']}}}id"), "")
            caminho = alvo if alvo.startswith("xl/") else "xl/" + alvo.lstrip("/")
            if caminho not in nomes:
                continue
            raiz = ET.fromstring(z.read(caminho))
            linhas = []
            for linha in raiz.iter(f"{{{NS['m']}}}row"):
                celulas = {}
                for c in linha.findall("m:c", NS):
                    idx = _coluna(c.get("r", "A1"))
                    tipo = c.get("t")
                    if tipo == "inlineStr":
                        valor = "".join(t.text or "" for t in c.iter(f"{{{NS['m']}}}t"))
                    else:
                        v = c.find("m:v", NS)
                        if v is None or v.text is None:
                            continue
                        if tipo == "s":
                            valor = compartilhadas[int(float(v.text))]
                        elif tipo in ("str", "e"):
                            valor = v.text
                        else:
                            try:
                                valor = float(v.text)
                            except ValueError:
                                valor = v.text
                    celulas[idx] = valor
                if celulas:
                    largura = max(celulas) + 1
                    linhas.append([celulas.get(i) for i in range(largura)])
            abas[nome] = linhas
    return abas


def numero(valor):
    if isinstance(valor, (int, float)):
        return float(valor)
    if valor is None:
        return None
    s = str(valor).strip().replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


# ---------------------------------------------------------------- SENATRAN
TIPOS_FROTA = [
    ("automovel", "Automóveis"), ("motocicleta", "Motocicletas"),
    ("motoneta", "Motonetas"), ("ciclomotor", "Ciclomotores"),
    ("caminhonete", "Caminhonetes"), ("camioneta", "Camionetas"),
    ("caminhao trator", "Caminhões-trator"), ("caminhao", "Caminhões"),
    ("micro-onibus", "Micro-ônibus"), ("micro onibus", "Micro-ônibus"),
    ("onibus", "Ônibus"), ("utilitario", "Utilitários"),
    ("reboque", "Reboques"), ("semirreboque", "Semirreboques"),
    ("trator", "Tratores"), ("outros", "Outros"), ("total", "Total"),
]


def extrair_frota(abas):
    """Procura a linha de Guaratinguetá-SP e mapeia colunas de tipo pelo cabeçalho."""
    for linhas in abas.values():
        cabecalho = None
        for i, linha in enumerate(linhas):
            textos = [norm(c) for c in linha]
            if any("municipio" in t for t in textos) and any("automovel" in t for t in textos):
                cabecalho = (i, textos)
                break
        if not cabecalho:
            continue
        idx_cab, textos = cabecalho
        col_municipio = next(i for i, t in enumerate(textos) if "municipio" in t)
        col_uf = next((i for i, t in enumerate(textos) if t in ("uf", "estado")), None)
        colunas_tipo = {}
        for i, t in enumerate(textos):
            for chave, rotulo in TIPOS_FROTA:
                if chave in t and rotulo not in colunas_tipo.values():
                    colunas_tipo[i] = rotulo
                    break
        for linha in linhas[idx_cab + 1:]:
            if col_municipio >= len(linha) or norm(linha[col_municipio]) != MUNICIPIO:
                continue
            if col_uf is not None and col_uf < len(linha) and norm(linha[col_uf]) not in ("sp", "sao paulo"):
                continue
            por_tipo, total = [], None
            for i, rotulo in sorted(colunas_tipo.items()):
                valor = numero(linha[i]) if i < len(linha) else None
                if valor is None:
                    continue
                if rotulo == "Total":
                    total = int(round(valor))
                else:
                    por_tipo.append({"tipo": rotulo, "veiculos": int(round(valor))})
            if por_tipo:
                soma = sum(t["veiculos"] for t in por_tipo)
                return {"total": total if total is not None else soma,
                        "por_tipo": por_tipo,
                        "soma_dos_tipos_confere_total": (total == soma) if total else None}
    return None


def coletar_frota():
    ano = datetime.now().year
    erros = []
    for tentativa in (ano, ano - 1):
        pagina = SENATRAN_PAGINAS[0].format(ano=tentativa)
        try:
            links = links_da_pagina(pagina)
        except Exception as exc:  # página do ano ainda não existe etc.
            erros.append(f"{pagina}: {exc}")
            continue
        candidatos = [href for href, _ in links
                      if "frota_por_municipio_e_tipo" in href.lower()
                      or "frota por municipio e tipo" in norm(_)]
        if not candidatos:
            erros.append(f"{pagina}: nenhum link 'Frota por Município e Tipo'")
            continue
        # O primeiro link da página é o mês mais recente.
        url = candidatos[0]
        bruto, _ = baixar(url)
        frota = extrair_frota(ler_xlsx(bruto))
        if not frota:
            raise RuntimeError(f"linha de Guaratinguetá não encontrada em {url}")
        m = re.search(r"(janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|"
                      r"setembro|outubro|novembro|dezembro)[_-](\d{4})", norm(url))
        frota["referencia_url"] = url
        frota["referencia"] = f"{m.group(1)}/{m.group(2)}" if m else "mês mais recente da página"
        frota["fonte"] = "SENATRAN/RENAVAM — Frota por Município e Tipo (planilha oficial)"
        return frota
    raise RuntimeError("; ".join(erros) or "SENATRAN inacessível")


# ---------------------------------------------------------------- ANP preços
COMBUSTIVEIS = ["gasolina comum", "gasolina aditivada", "etanol", "diesel s10",
                "diesel s500", "oleo diesel", "gnv", "glp"]


def extrair_precos(abas):
    """Linhas de Guaratinguetá no resumo semanal: guarda a linha inteira com o
    cabeçalho da aba, sem presumir o layout exato da planilha da ANP."""
    achados = []
    for nome_aba, linhas in abas.items():
        cabecalho = None
        for linha in linhas[:15]:
            textos = [norm(c) for c in linha]
            if any("municipio" in t or "produto" in t or "combustivel" in t for t in textos):
                cabecalho = [str(c) if c is not None else "" for c in linha]
        for linha in linhas:
            if any(norm(c) == MUNICIPIO for c in linha):
                achados.append({"aba": nome_aba, "cabecalho": cabecalho,
                                "valores": [c for c in linha]})
    return achados or None


def coletar_precos():
    links = links_da_pagina(ANP_LPC_PAGINA)
    candidatos = [href for href, _ in links if "resumo_semanal_lpc" in href.lower()]
    if not candidatos:
        raise RuntimeError("nenhum resumo_semanal_lpc na página da ANP")
    url = candidatos[0]  # semana mais recente primeiro
    bruto, _ = baixar(url)
    linhas = extrair_precos(ler_xlsx(bruto))
    if not linhas:
        raise RuntimeError(f"Guaratinguetá não encontrada em {url}")
    m = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})", url)
    return {"semana_anp": f"{m.group(1)} a {m.group(2)}" if m else "semana mais recente",
            "fonte": "ANP/LPC — resumo semanal oficial (planilha)",
            "url": url, "linhas_municipio": linhas,
            "nota": "linhas brutas da planilha oficial com cabeçalho; conferir o "
                    "mapeamento de colunas antes de publicar médias novas"}


# ---------------------------------------------------------------- ANP vendas
def extrair_vendas_csv(bruto):
    texto = bruto.decode("utf-8-sig", "replace")
    amostra = texto[:4096]
    delimitador = ";" if amostra.count(";") >= amostra.count(",") else ","
    leitor = csv.DictReader(io.StringIO(texto), delimiter=delimitador)
    if not leitor.fieldnames:
        return None
    campos = {norm(f): f for f in leitor.fieldnames}
    col_ibge = next((campos[k] for k in campos if "ibge" in k), None)
    col_ano = next((campos[k] for k in campos if k == "ano"), None)
    col_vendas = next((campos[k] for k in campos if "venda" in k), None)
    if not (col_ano and col_vendas):
        return None
    serie = []
    for registro in leitor:
        if col_ibge and str(registro.get(col_ibge, "")).strip().split(".")[0] != IBGE:
            continue
        if not col_ibge and MUNICIPIO not in norm(" ".join(str(v) for v in registro.values())):
            continue
        ano, litros = numero(registro.get(col_ano)), numero(registro.get(col_vendas))
        if ano and litros is not None:
            serie.append({"ano": int(ano), "litros": litros})
    return sorted(serie, key=lambda p: p["ano"]) or None


def coletar_vendas():
    links = links_da_pagina(ANP_VENDAS_PAGINA)
    alvos = {"gasolina_c": "gasolina c", "etanol_hidratado": "etanol hidratado",
             "oleo_diesel": "oleo diesel"}
    resultado = {}
    for chave, trecho in alvos.items():
        candidatos = [href for href, texto in links
                      if trecho in norm(texto) and "municipio" in norm(texto)
                      and href.lower().endswith(".csv")]
        if not candidatos:
            candidatos = [href for href, _ in links
                          if trecho.replace(" ", "-") in href.lower()
                          and href.lower().endswith(".csv")]
        if not candidatos:
            resultado[chave] = {"status": "link_csv_nao_encontrado_na_pagina"}
            continue
        bruto, _ = baixar(candidatos[0])
        serie = extrair_vendas_csv(bruto)
        resultado[chave] = ({"url": candidatos[0], "serie_anual_litros": serie}
                            if serie else {"url": candidatos[0],
                                           "status": "codigo_ibge_nao_encontrado_no_csv"})
    if not any("serie_anual_litros" in v for v in resultado.values()):
        raise RuntimeError(f"nenhuma série de vendas extraída: {resultado}")
    return {"status": "capturado", "fonte": "ANP dados abertos — vendas anuais por "
            "município (litros), filtro código IBGE 3518404",
            "ressalva_dutra": "litros vendidos no município incluem o abastecimento "
            "do fluxo de passagem da Dutra (BR-116); não é consumo da frota local",
            "por_combustivel": resultado}


# ---------------------------------------------------------------- cruzamentos
def cruzamentos(frota_total):
    return [
        {"indicador": "Frota por habitante", "valor": round(frota_total / POPULACAO_2026, 4),
         "unidade": "veículos/habitante",
         "equivalente": f"{frota_total / POPULACAO_2026 * 100:.2f} veículos por 100 habitantes",
         "formula": f"{frota_total} / {POPULACAO_2026}"},
        {"indicador": "Veículos por km de malha viária OSM",
         "valor": round(frota_total / MALHA_OSM_KM, 2), "unidade": "veículos/km",
         "equivalente": f"{MALHA_OSM_KM / frota_total * 1000:.2f} km por 1.000 veículos",
         "formula": f"{frota_total} / {MALHA_OSM_KM}"},
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="testa os parsers sem rede")
    ap.add_argument("--saida", default=str(Path(__file__).resolve().parents[2] / "data" / "mobilidade.json"))
    args = ap.parse_args()
    if args.self_test:
        codigo = self_test()
        return {"detalhe": "mobilidade self-test offline OK",
                "novos": 0, "atualizados": 0, "descartados": codigo}

    caminho = Path(args.saida)
    dados = json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else {}
    erros = {}
    for secao, funcao in (("frota_coletada", coletar_frota),
                          ("precos_coletados", coletar_precos),
                          ("vendas_combustivel", coletar_vendas)):
        try:
            dados[secao] = funcao()
            print(f"OK  {secao}")
        except Exception as exc:
            erros[secao] = str(exc)
            print(f"ERRO {secao}: {exc}", file=sys.stderr)
    if "frota_coletada" in dados and isinstance(dados["frota_coletada"].get("total"), int):
        dados["cruzamentos_coletados"] = cruzamentos(dados["frota_coletada"]["total"])
    meta = dados.setdefault("meta", {})
    meta["gerado_em"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    meta["versao_ferramenta"] = VERSAO
    meta["coleta_erros"] = erros
    # v1.8: gravação pela infraestrutura comum (atômica + trava de
    # monotonicidade) e retorno dict padrão de executar_fontes — antes
    # escrevia direto e devolvia int, o que quebrava mensal.py com
    # AttributeError em resultado.get(...).
    gravou = gravar_json(str(caminho), dados)
    print(f"Gravado em {caminho} (erros: {len(erros)}, mudou: {gravou})")
    if len(erros) >= 3:
        raise RuntimeError(f"mobilidade: todas as seções falharam: {erros}")
    ok = [s for s in ("frota_coletada", "precos_coletados",
                      "vendas_combustivel") if s not in erros]
    return {"detalhe": f"mobilidade: seções ok {ok}"
                       + (f"; erros em {sorted(erros)}" if erros else ""),
            "novos": 0, "atualizados": 1 if gravou else 0,
            "descartados": len(erros)}


def _xlsx_sintetico(linhas):
    """Monta um .xlsx mínimo (inlineStr + números) para o self-test."""
    def celula(ref, valor):
        if isinstance(valor, (int, float)):
            return f'<c r="{ref}"><v>{valor}</v></c>'
        texto = str(valor).replace("&", "&amp;").replace("<", "&lt;")
        return f'<c r="{ref}" t="inlineStr"><is><t>{texto}</t></is></c>'

    def ref(col, lin):
        letras = ""
        col += 1
        while col:
            col, resto = divmod(col - 1, 26)
            letras = chr(65 + resto) + letras
        return f"{letras}{lin}"

    corpo = "".join(
        f'<row r="{i + 1}">' + "".join(celula(ref(j, i + 1), v) for j, v in enumerate(linha)) + "</row>"
        for i, linha in enumerate(linhas))
    folha = ('<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/'
             f'spreadsheetml/2006/main"><sheetData>{corpo}</sheetData></worksheet>')
    livro = ('<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/'
             'spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/'
             'officeDocument/2006/relationships"><sheets>'
             '<sheet name="Frota" sheetId="1" r:id="rId1"/></sheets></workbook>')
    rels = ('<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/'
            'package/2006/relationships"><Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/></Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml", livro)
        z.writestr("xl/_rels/workbook.xml.rels", rels)
        z.writestr("xl/worksheets/sheet1.xml", folha)
    return buf.getvalue()


def self_test():
    abas = ler_xlsx(_xlsx_sintetico([
        ["UF", "Município", "Automóvel", "Motocicleta", "Ônibus", "Total"],
        ["SP", "Guaratinguetá", 49503, 22148, 591, 72242],
        ["SP", "Lorena", 1, 2, 3, 6],
    ]))
    frota = extrair_frota(abas)
    assert frota and frota["total"] == 72242, frota
    assert {t["tipo"] for t in frota["por_tipo"]} == {"Automóveis", "Motocicletas", "Ônibus"}
    assert frota["soma_dos_tipos_confere_total"] is True
    vendas = extrair_vendas_csv(
        "ANO;UF;MUNICÍPIO;CÓDIGO IBGE;VENDAS\n"
        "2023;SP;Guaratinguetá;3518404;1.234.567,89\n"
        "2024;SP;Guaratinguetá;3518404;2000000,00\n"
        "2024;SP;Lorena;3527203;10,00\n".encode("utf-8"))
    assert vendas == [{"ano": 2023, "litros": 1234567.89},
                      {"ano": 2024, "litros": 2000000.0}], vendas
    assert cruzamentos(87267)[0]["valor"] == round(87267 / POPULACAO_2026, 4)
    print("self-test OK: xlsx, frota, vendas CSV e cruzamentos")
    return 0


if __name__ == "__main__":
    _r = main()
    raise SystemExit(0 if isinstance(_r, dict) else _r)
