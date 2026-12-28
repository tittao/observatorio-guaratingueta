#!/usr/bin/env python3
"""Proveniência versionada dos JSON temáticos (Mottas, Piagui, Jardim Rony,
Plano Diretor): lista cada campo/bloco com a fonte documento+página quando ela
consta no próprio JSON, e declara a lacuna quando não consta.

Não inventa citação: só reconhece o que está escrito no JSON atual --
  * campo `fonte`/`fontes`/`curva_fonte` do bloco (vale para os campos do bloco);
  * último elemento de item de lista quando é citação (ex.: historico/estrutura
    dos Mottas: ["...", "...", "RT-003, p.6"]);
  * citação dentro do próprio texto do campo (RT-003, p.23-25; DOE 29/11/1973,
    p.8; arts. 81-88; págs. 110-120; Ofício 066/2023, p.1; tabela 1612...).
Sem nenhuma dessas marcas, a linha sai como LACUNA declarada: só existe a
`meta.fonte` do arquivo inteiro, sem documento+página por campo. Página/artigo
é coluna própria: citação de documento sem página também é lacuna de página.

Os extratores são a tabela TEMAS abaixo (arquivo, título e blocos esperados),
versionada junto com o código: bloco novo/removido no JSON aparece no
documento gerado e faz `--validar` falhar até a tabela ser atualizada.

Uso:
  python3 scripts/proveniencia_tematicos.py            # regenera docs/proveniencia-tematicos.md
  python3 scripts/proveniencia_tematicos.py --validar  # só confere (exit 1 se divergir)
  python3 scripts/proveniencia_tematicos.py --saida OUTRO.md
Somente biblioteca padrão. Saída determinística (sem carimbo de hora; traz o
SHA-256 de cada JSON de entrada).
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VERSAO_EXTRATOR = "1.0 (v1.9 Beta)"

# Extratores versionados: um por tema. `blocos_esperados` é o contrato com o
# JSON atual; divergência é declarada no documento e reprova --validar.
TEMAS = [
    {"slug": "mottas", "titulo": "Barragem dos Mottas", "arquivo": "data/mottas.json",
     "blocos_esperados": ["bacia", "cotas", "curva_cota_volume", "curva_fonte",
                          "divergencia_datum", "estrutura", "fontes_continuas",
                          "hidrologia", "historico", "identificacao", "lacunas",
                          "meta", "ruptura", "seguranca"]},
    {"slug": "piagui", "titulo": "Barragem Piagui e o arroz", "arquivo": "data/piagui.json",
     "blocos_esperados": ["arroz", "barragem", "indicadores", "meta", "polder"]},
    {"slug": "jardim-rony", "titulo": "Jardim Rony e o pôlder urbano",
     "arquivo": "data/jardim-rony.json",
     "blocos_esperados": ["drenagem_bombas", "historico", "indicadores", "lacunas",
                          "leitura", "meta", "sistema"]},
    {"slug": "plano-diretor", "titulo": "Plano Diretor (LC 56/2022)",
     "arquivo": "data/plano-diretor.json",
     "blocos_esperados": ["diretrizes", "indicadores", "lei", "macrozonas",
                          "mapas_anexos", "mapas_nota", "meta", "prazos_art289",
                          "zonas_especiais", "zonas_urbanas"]},
]

# Marcas de citação reconhecidas dentro de um texto. Ordem importa: as mais
# específicas (com página) primeiro.
PADROES_CITACAO = [
    r"RT-\d{3}[^.;:)]*",
    r"DOE\s+\d{2}/\d{2}/\d{4}[^.;:)]*",
    r"Decreto(?:\s+(?:Estadual|Municipal|estadual|municipal))?\s+n?[ºo]?\s*[\d.]+(?:/\d{4})?[^.;:)]*",
    r"Of[íi]cios?\s+(?:CVNF\s+)?[\d/]+(?:\s+e\s+[\d/]+)?[^.;:)]*",
    r"Lei Complementar\s+n?[ºo]?\s*[\d/]+[^.;:)]*",
    r"LC\s+\d+/\d+[^.;:)]*",
    r"Conv[êe]nio\s+[\d./]+[^.;:)]*",
    r"Processo(?:\s+Administrativo)?\s+n?[ºo]?\s*[\w.-]+[^.;:)]*",
    r"(?:PAM\s+)?tabela\s+\d+[^.;:)]*",
    r"prancha\s+[\w.]+[^.;:)]*",
    r"relat[óo]rio fotogr[áa]fico\s+\d{4}[^.;:)]*",
    r"Portaria\s+\w+\s+n?[ºo]?\s*[\d./]+[^.;:)]*",
    r"Instru[çc][ãa]o T[ée]cnica\s+[^.;:)]*",
    r"SNISB(?:/ANA)?",
    r"SIDRA",
    r"API SIBH",
    r"PSB",
]
PADRAO_PAGINA = re.compile(
    r"(?:\bp\.|\bp[áa]gs?\.|\bfls\.|\barts?\.)\s*[\d][\d\s,–—/-]*")
CHAVES_FONTE = ("fonte", "fontes", "curva_fonte")


def sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def citacoes_no_texto(texto: str):
    achadas = []
    for padrao in PADROES_CITACAO:
        for m in re.finditer(padrao, texto):
            trecho = m.group(0).strip(" ,")
            if trecho and trecho not in achadas:
                achadas.append(trecho)
    return achadas


def paginas_no_texto(texto: str):
    return [m.group(0).strip(" ,") for m in PADRAO_PAGINA.finditer(texto or "")]


def parece_citacao(texto) -> bool:
    """Último elemento de item de lista é citação (curto e com marca de fonte)."""
    return (isinstance(texto, str) and len(texto) <= 120
            and bool(citacoes_no_texto(texto) or paginas_no_texto(texto)))


def resumo_valor(valor, limite=150):
    if isinstance(valor, str):
        texto = valor
    elif isinstance(valor, list):
        texto = "; ".join(resumo_valor(v, 60) for v in valor)
    elif isinstance(valor, dict):
        texto = "; ".join(f"{k}={resumo_valor(v, 40)}" for k, v in valor.items())
    elif valor is None:
        texto = "null"
    else:
        texto = str(valor)
    texto = " ".join(texto.split())
    return texto[:limite] + ("…" if len(texto) > limite else "")


def coletar_linhas(no, caminho, herdada=None):
    """Uma linha por campo/bloco: (caminho, valor, fonte, pagina, status).

    `herdada` = (citação, origem) do campo fonte/fontes do bloco pai.
    """
    linhas = []
    if isinstance(no, dict):
        fonte_bloco = next((no[k] for k in CHAVES_FONTE
                            if isinstance(no.get(k), str)), None)
        herdada_filhos = ((fonte_bloco, f"campo fonte do bloco `{caminho or 'raiz'}`")
                          if fonte_bloco else herdada)
        for chave in sorted(no):
            filho = f"{caminho}.{chave}" if caminho else chave
            if chave in CHAVES_FONTE and isinstance(no[chave], str):
                linhas.append(montar_linha(filho, no[chave], no[chave],
                                           "campo fonte do próprio bloco"))
            else:
                linhas += coletar_linhas(no[chave], filho, herdada_filhos)
        return linhas
    if isinstance(no, list):
        if all(not isinstance(v, (dict, list)) for v in no):
            return [montar_linha(caminho, no, None, None, herdada)]
        for i, item in enumerate(no):
            filho = f"{caminho}[{i}]"
            if (isinstance(item, list) and len(item) >= 2
                    and parece_citacao(item[-1])):
                linhas.append(montar_linha(filho, item[:-1], item[-1],
                                           "último elemento do item (citação no JSON)"))
            else:
                linhas += coletar_linhas(item, filho, herdada)
        return linhas
    return [montar_linha(caminho, no, None, None, herdada)]


def montar_linha(caminho, valor, fonte_explicita, origem_fonte, herdada=None):
    texto = valor if isinstance(valor, str) else resumo_valor(valor, 400)
    if fonte_explicita:
        fonte, origem = fonte_explicita, origem_fonte
    elif isinstance(valor, str) and citacoes_no_texto(valor):
        fonte = "; ".join(citacoes_no_texto(valor))
        origem = "citação dentro do próprio campo"
    elif herdada:
        fonte, origem = herdada
    else:
        fonte = origem = None
    paginas = paginas_no_texto(fonte or "") or paginas_no_texto(texto)
    if fonte and paginas:
        status = "documento + página/artigo no JSON"
    elif fonte:
        status = "documento no JSON; página não consta (lacuna de página)"
    else:
        status = ("LACUNA: sem fonte por campo no JSON "
                  "(só a meta.fonte do arquivo; documento+página não constam)")
    return {"caminho": caminho, "valor": resumo_valor(valor),
            "fonte": fonte or "—", "origem": origem or "—",
            "pagina": "; ".join(paginas) if paginas else "não consta",
            "status": status}


def lacunas_declaradas(no, caminho=""):
    """Itens de qualquer chave `lacunas` do JSON, verbatim."""
    achadas = []
    if isinstance(no, dict):
        for chave, valor in no.items():
            filho = f"{caminho}.{chave}" if caminho else chave
            if chave == "lacunas" and isinstance(valor, list):
                achadas += [(filho, str(item)) for item in valor]
            else:
                achadas += lacunas_declaradas(valor, filho)
    elif isinstance(no, list):
        for i, item in enumerate(no):
            achadas += lacunas_declaradas(item, f"{caminho}[{i}]")
    return achadas


def esc(texto):
    return str(texto).replace("|", "\\|").replace("\n", " ")


def gerar_documento():
    partes = [
        "# Proveniência dos JSON temáticos",
        "",
        f"Gerado por `scripts/proveniencia_tematicos.py` (extrator v{VERSAO_EXTRATOR}) "
        "a partir dos JSON atuais. Não editar à mão: rode o script. "
        "`--validar` confere sem escrever.",
        "",
        "Regra: cada campo/bloco lista a fonte documento+página **quando ela "
        "consta no próprio JSON** (campo `fonte`/`fontes` do bloco, citação como "
        "último elemento do item, ou citação dentro do texto do campo). Sem essa "
        "marca, a linha declara a lacuna — a `meta.fonte` do arquivo inteiro não "
        "é atribuída a campo nenhum, para não inventar precisão.",
        "",
    ]
    problemas = []
    for tema in TEMAS:
        caminho = RAIZ / tema["arquivo"]
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        meta = dados.get("meta", {})
        blocos = sorted(dados)
        faltando = [b for b in tema["blocos_esperados"] if b not in dados]
        novos = [b for b in blocos if b not in tema["blocos_esperados"]]
        if faltando or novos:
            problemas.append(f"{tema['arquivo']}: blocos faltando={faltando} novos={novos}")
        linhas = []
        for bloco in blocos:
            if bloco == "meta":
                continue  # meta é o cabeçalho do tema, não campo temático
            linhas += coletar_linhas(dados[bloco], bloco)
        com_pagina = sum(1 for l in linhas if l["status"].startswith("documento +"))
        so_documento = sum(1 for l in linhas if l["status"].startswith("documento no"))
        lacuna = len(linhas) - com_pagina - so_documento
        partes += [
            f"## {tema['titulo']} — `{tema['arquivo']}`",
            "",
            f"- SHA-256 do JSON: `{sha256(caminho)}`",
            f"- meta.fonte (arquivo inteiro): {meta.get('fonte', 'não consta')}",
            f"- meta.cobertura: {meta.get('cobertura', 'não consta')}",
            f"- meta.periodo: {meta.get('periodo', 'não consta')}",
            f"- meta.gerado_em: {meta.get('gerado_em', 'não consta')}",
            f"- meta.ressalvas: {meta.get('ressalvas', 'não consta')}",
            f"- Campos/blocos listados: {len(linhas)} "
            f"({com_pagina} com documento+página/artigo, {so_documento} com documento "
            f"sem página, {lacuna} em lacuna declarada)",
        ]
        if faltando or novos:
            partes.append(f"- **Divergência de blocos vs extrator v{VERSAO_EXTRATOR}:** "
                          f"faltando={faltando or '[]'} novos={novos or '[]'} "
                          "(atualizar TEMAS no script)")
        lacunas = lacunas_declaradas(dados)
        if lacunas:
            partes += ["", "Lacunas já declaradas no JSON:"]
            partes += [f"- `{onde}`: {texto}" for onde, texto in lacunas]
        partes += ["", "| Campo/bloco | Valor (resumo) | Fonte no JSON | Origem da citação "
                   "| Página/artigo | Status |",
                   "|---|---|---|---|---|---|"]
        for l in linhas:
            partes.append("| `{}` | {} | {} | {} | {} | {} |".format(
                esc(l["caminho"]), esc(l["valor"]), esc(l["fonte"]),
                esc(l["origem"]), esc(l["pagina"]), esc(l["status"])))
        partes.append("")
    return "\n".join(partes).rstrip() + "\n", problemas


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--validar", action="store_true",
                    help="não escreve; exit 1 se o documento divergir do gerado "
                         "ou se os blocos divergirem do extrator")
    ap.add_argument("--saida", default=str(RAIZ / "docs" / "proveniencia-tematicos.md"),
                    help="arquivo de saída (padrão: docs/proveniencia-tematicos.md)")
    args = ap.parse_args()
    documento, problemas = gerar_documento()
    saida = Path(args.saida)
    if args.validar:
        atual = saida.read_text(encoding="utf-8") if saida.exists() else None
        if atual != documento:
            print(f"DIVERGE: {saida} difere do documento gerado dos JSON atuais; "
                  "rode sem --validar para regenerar", file=sys.stderr)
            return 1
        if problemas:
            for p in problemas:
                print("DIVERGE:", p, file=sys.stderr)
            return 1
        print(f"ok: {saida} confere com os JSON atuais "
              f"(extrator v{VERSAO_EXTRATOR}, {len(TEMAS)} temas)")
        return 0
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(documento, encoding="utf-8")
    print(f"gerado: {saida} ({len(documento.splitlines())} linhas, "
          f"extrator v{VERSAO_EXTRATOR})")
    for p in problemas:
        print("AVISO:", p, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
