#!/usr/bin/env python3
"""Regenera as tabelas/figuras principais do artigo a partir dos JSON versionados.

Entradas (somente estas, todas versionadas no repositório):
  data/validacao.json  -- agregados de validação (hindcast, ERA5xANA, QC,
                          defluência x vazão) calculados por scripts/validacao.py
  data/chuva.json      -- série diária ANA 58204000 (serie_diaria) + normais
  data/cemaden.json    -- séries diárias das 3 estações CEMADEN

O que é RECALCULADO aqui, da série bruta dos snapshots (chuva + cemaden):
  * QC antes/depois: maior sequência seca (com e sem o período suspeito
    set-nov/2019) e climatologia out+nov por ano (média/mediana com e sem 2019);
  * hindcast do semáforo dia a dia (regra v1.8 declarada em validacao.json):
    frequência por cor (chuva e alagamento), por ano, matriz de confusão
    nível>=2 com POD/FAR/CSI/POFD e IC95 de Wilson, sensibilidade aos
    limiares (x0,85 / x1,00 / x1,15) e o efeito contrafactual do piso
    chuva48>=10 mm (condição v1.8).

O que é TRANSCRITO do agregado em validacao.json (a série bruta correspondente
-- ERA5, defluência ONS, vazão ANA -- não está nos três JSON de entrada, logo
não é recalculável só com eles; a origem é declarada em cada CSV/README):
  * ERA5 x ANA (resumo, por ano, por faixa, categórico -- POD/FAR/CSI do
    categórico são recalculados das contagens tp/fp/fn transcritas);
  * correlação defluência x vazão bruta e pré-branqueada AR(1) por defasagem;
  * tabelas de QC por estação (períodos suspeitos, sequências, lacunas).

Toda saída é conferida contra validacao.json (conferencia.csv): divergência
além da tolerância de arredondamento faz o script sair com código != 0.

Somente biblioteca padrão. Sem matplotlib: figuras são SVG simples gerados
aqui. Uso:
  python3 scripts/reproduzir_artigo.py [--saida PASTA]   (padrão: saida-artigo/)
"""
import argparse
import csv
import hashlib
import html
import json
import math
import statistics
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENTRADAS = ["data/validacao.json", "data/chuva.json", "data/cemaden.json"]
CORES = ["verde", "amarelo", "laranja", "vermelho"]
CORES_HEX = {"verde": "#2e7d32", "amarelo": "#f9a825",
             "laranja": "#ef6c00", "vermelho": "#c62828"}


# ---------------------------------------------------------------- utilidades
def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    h.update(caminho.read_bytes())
    return h.hexdigest()


def carregar(rel: str):
    return json.loads((RAIZ / rel).read_text(encoding="utf-8"))


def fmt(x, casas=3):
    if x is None:
        return ""
    if isinstance(x, bool):
        return str(x).lower()
    if isinstance(x, float):
        return f"{x:.{casas}f}".rstrip("0").rstrip(".") if casas else f"{x:.0f}"
    return x


def escrever_csv(pasta: Path, nome: str, cabecalho, linhas):
    with open(pasta / nome, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        for linha in linhas:
            w.writerow([fmt(v) if isinstance(v, float) else v for v in linha])
    return nome


def ic_wilson(k: int, n: int):
    """IC95 de Wilson para proporção k/n (mesma definição de validacao.py)."""
    if n == 0:
        return [None, None]
    z = 1.959963984540054
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    margem = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, centro - margem), 3), round(min(1.0, centro + margem), 3)]


def metricas_matriz(tp, fp, fn, tn):
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "pod": round(tp / (tp + fn), 3) if tp + fn else None,
        "pod_ic95": ic_wilson(tp, tp + fn),
        "far": round(fp / (tp + fp), 3) if tp + fp else None,
        "far_ic95": ic_wilson(fp, tp + fp),
        "csi": round(tp / (tp + fp + fn), 3) if tp + fp + fn else None,
        "pofd": round(fp / (fp + tn), 4) if fp + tn else None,
        "vies_frequencia": round((tp + fp) / (tp + fn), 1) if tp + fn else None,
    }


class Conferencia:
    """Compara valor recalculado/transcrito com o publicado em validacao.json."""

    def __init__(self):
        self.linhas = []

    def conferir(self, item, recalculado, publicado, tol=0.0):
        if recalculado is None or publicado is None:
            ok = recalculado is publicado
            dif = ""
        elif isinstance(recalculado, (int, float)) and isinstance(publicado, (int, float)):
            dif = round(abs(recalculado - publicado), 6)
            ok = dif <= tol
        else:
            dif = ""
            ok = str(recalculado) == str(publicado)
        self.linhas.append([item, recalculado, publicado, dif,
                            "ok" if ok else "DIVERGE"])
        return ok

    @property
    def divergencias(self):
        return [l for l in self.linhas if l[4] != "ok"]


# ---------------------------------------------------------------- SVG simples
def _svg_abrir(largura, altura, titulo, subtitulo=""):
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" '
              f'height="{altura}" viewBox="0 0 {largura} {altura}" '
              f'font-family="sans-serif" font-size="12">',
              f'<rect width="{largura}" height="{altura}" fill="white"/>',
              f'<text x="{largura/2}" y="24" text-anchor="middle" '
              f'font-size="15" font-weight="bold">{html.escape(titulo)}</text>']
    if subtitulo:
        partes.append(f'<text x="{largura/2}" y="42" text-anchor="middle" '
                      f'fill="#555">{html.escape(subtitulo)}</text>')
    return partes


def svg_barras(pasta, nome, titulo, subtitulo, rotulos, series, unidade="",
               linha_ref=None, rotulo_ref="", cores_series=None):
    """Barras agrupadas. series = [(nome, [valores], cor|None), ...]."""
    largura, altura = 860, 460
    x0, x1, y0, y1 = 70, 830, 70, 390
    valores = [v for _, vs, _ in series for v in vs if v is not None]
    if linha_ref is not None:
        valores.append(linha_ref)
    vmax = max(valores) * 1.15 if valores and max(valores) > 0 else 1
    vmin = min(0.0, min(valores) * 1.15) if valores else 0.0
    def Y(v):
        return y1 - (v - vmin) / (vmax - vmin) * (y1 - y0)
    p = _svg_abrir(largura, altura, titulo, subtitulo)
    for i in range(6):
        v = vmin + (vmax - vmin) * i / 5
        p.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#ddd"/>')
        p.append(f'<text x="{x0-6}" y="{Y(v)+4:.1f}" text-anchor="end">{v:.0f}{unidade}</text>')
    p.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="#333"/>')
    grupo = (x1 - x0) / max(len(rotulos), 1)
    largura_barra = grupo * 0.8 / max(len(series), 1)
    padrao = ["#1565c0", "#ef6c00", "#2e7d32", "#6a1b9a"]
    for gi, rotulo in enumerate(rotulos):
        gx = x0 + gi * grupo
        for si, (_, vs, cor) in enumerate(series):
            v = vs[gi]
            if v is None:
                continue
            cor = cor or (cores_series[gi] if cores_series else padrao[si % len(padrao)])
            bx = gx + grupo * 0.1 + si * largura_barra
            topo, base = min(Y(v), Y(0)), max(Y(v), Y(0))
            p.append(f'<rect x="{bx:.1f}" y="{topo:.1f}" width="{largura_barra*0.9:.1f}" '
                     f'height="{max(base-topo,1):.1f}" fill="{cor}"/>')
            p.append(f'<text x="{bx+largura_barra*0.45:.1f}" y="{topo-3:.1f}" '
                     f'text-anchor="middle" font-size="10">{v:g}</text>')
        p.append(f'<text x="{gx+grupo/2:.1f}" y="{y1+18}" text-anchor="middle">'
                 f'{html.escape(str(rotulo))}</text>')
    if linha_ref is not None:
        p.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(linha_ref):.1f}" y2="{Y(linha_ref):.1f}" '
                 f'stroke="#c62828" stroke-dasharray="6 3"/>')
        p.append(f'<text x="{x1}" y="{Y(linha_ref)-5:.1f}" text-anchor="end" fill="#c62828">'
                 f'{html.escape(rotulo_ref)} = {linha_ref:g}{unidade}</text>')
    lx = x0
    for si, (nome_serie, _, cor) in enumerate(series):
        if len(series) == 1 and not nome_serie:
            break
        cor = cor or padrao[si % len(padrao)]
        p.append(f'<rect x="{lx}" y="{altura-34}" width="12" height="12" fill="{cor}"/>')
        p.append(f'<text x="{lx+16}" y="{altura-23}">{html.escape(nome_serie)}</text>')
        lx += 16 + 9 * len(nome_serie) + 30
    p.append("</svg>")
    (pasta / nome).write_text("\n".join(p) + "\n", encoding="utf-8")
    return nome


def svg_linhas(pasta, nome, titulo, subtitulo, xs, series):
    """Linhas com IC opcional. series = [(nome, [y], cor, [(lo,hi)]|None)]."""
    largura, altura = 860, 460
    x0, x1, y0, y1 = 70, 830, 70, 390
    valores = [v for _, vs, _, _ in series for v in vs if v is not None]
    vmax = max(valores) * 1.2 if valores else 1
    vmin = min(0.0, min(valores) * 1.4) if valores else 0.0
    def X(i):
        return x0 + i * (x1 - x0) / max(len(xs) - 1, 1)
    def Y(v):
        return y1 - (v - vmin) / (vmax - vmin) * (y1 - y0)
    p = _svg_abrir(largura, altura, titulo, subtitulo)
    for i in range(6):
        v = vmin + (vmax - vmin) * i / 5
        p.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#ddd"/>')
        p.append(f'<text x="{x0-6}" y="{Y(v)+4:.1f}" text-anchor="end">{v:.2f}</text>')
    p.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="#333"/>')
    for i, x in enumerate(xs):
        p.append(f'<text x="{X(i):.1f}" y="{y1+18}" text-anchor="middle">{html.escape(str(x))}</text>')
    for nome_serie, vs, cor, ics in series:
        pontos = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vs) if v is not None)
        p.append(f'<polyline points="{pontos}" fill="none" stroke="{cor}" stroke-width="2"/>')
        for i, v in enumerate(vs):
            if v is None:
                continue
            if ics and ics[i]:
                lo, hi = ics[i]
                p.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{Y(lo):.1f}" '
                         f'y2="{Y(hi):.1f}" stroke="{cor}" stroke-width="1"/>')
            p.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="3.5" fill="{cor}"/>')
            p.append(f'<text x="{X(i):.1f}" y="{Y(v)-8:.1f}" text-anchor="middle" '
                     f'font-size="10">{v:g}</text>')
    lx = x0
    for nome_serie, _, cor, _ in series:
        p.append(f'<rect x="{lx}" y="{altura-34}" width="12" height="12" fill="{cor}"/>')
        p.append(f'<text x="{lx+16}" y="{altura-23}">{html.escape(nome_serie)}</text>')
        lx += 16 + 9 * len(nome_serie) + 30
    p.append("</svg>")
    (pasta / nome).write_text("\n".join(p) + "\n", encoding="utf-8")
    return nome


def svg_regra_semaforo(pasta, nome, regra, efeito):
    largura, altura = 860, 430
    lim = regra["chuva48_limiares_mm"]
    p = _svg_abrir(largura, altura, "Regra do semáforo de alagamento (v1.8)",
                   "nível pela chuva48 prevista; bônus só com chuva48 >= 10 mm (piso)")
    rotulos = [f"verde\nchuva48 < {lim[0]:g} mm", f"amarelo\n{lim[0]:g}–{lim[1]:g} mm",
               f"laranja\n{lim[1]:g}–{lim[2]:g} mm", f"vermelho\n>= {lim[2]:g} mm"]
    for i, cor in enumerate(CORES):
        x = 60 + i * 195
        p.append(f'<rect x="{x}" y="90" width="175" height="78" rx="10" fill="{CORES_HEX[cor]}"/>')
        for j, trecho in enumerate(rotulos[i].split("\n")):
            p.append(f'<text x="{x+87}" y="{122+j*22}" text-anchor="middle" fill="white" '
                     f'font-weight="bold">{html.escape(trecho)}</text>')
        if i < 3:
            p.append(f'<text x="{x+185}" y="135" text-anchor="middle" font-size="18">→</text>')
    linhas = [
        "+1 nível se solo saturado: solo30 > 300 mm ou solo15 > 150 mm (ANA antecedente, termina em D-1)",
        "+1 nível se maior estação CEMADEN >= 30 mm/72 h antecedentes (3/3 dias)",
        "teto: vermelho (nível 3). Bônus só com chuva48 >= 10 mm — sem o piso, "
        f"{efeito['dias_secos_que_a_condicao_impediu_de_subir']} dias secos subiriam a laranja+ "
        f"({efeito['dias_laranja_ou_mais_sem_condicao_contrafactual']} contra "
        f"{efeito['dias_laranja_ou_mais_com_condicao']} dias laranja+ no hindcast)",
        "não aplicado no hindcast: piso de aviso INMET e intensidade horária >= 10 mm/h "
        "(sem série diária equivalente)",
        "hindcast: chuva48 = ANA observada D+D+1 (proxy perfeita declarada; valida limiares, não a previsão)",
    ]
    for i, texto in enumerate(linhas):
        p.append(f'<text x="60" y="{215+i*38}">{html.escape(texto)}</text>')
    p.append("</svg>")
    (pasta / nome).write_text("\n".join(p) + "\n", encoding="utf-8")
    return nome


# ---------------------------------------------------------------- recálculos
def serie_ana(chuva):
    return {date.fromisoformat(d): v for d, v in chuva["serie_diaria"]}


def maior_sequencia_seca(chuva, excluir=frozenset()):
    melhor = (0, None, None)
    atual, inicio = 0, None
    for ds, valor in chuva["serie_diaria"]:
        dia = date.fromisoformat(ds)
        if valor == 0 and dia not in excluir:
            if atual == 0:
                inicio = dia
            atual += 1
            if atual > melhor[0]:
                melhor = (atual, inicio, dia)
        else:
            atual = 0
    return {"dias": melhor[0], "inicio": melhor[1].isoformat(),
            "fim": melhor[2].isoformat()}


def soma_janela(serie, fim, n_dias):
    valores = [serie.get(fim - timedelta(days=i)) for i in range(n_dias)]
    valores = [v for v in valores if v is not None]
    return sum(valores), len(valores)


def nivel_dia(dia, ana, cemaden, fator=1.0, condicional=True):
    """Réplica da regra declarada em validacao.json (hindcast_semaforo.regra_aplicada).

    chuva48 = ANA(D)+ANA(D+1); solo30/solo15 e CEMADEN72 antecedentes estritos
    (terminam em D-1); cobertura mínima de solo 27/30 e 13/15 dias;
    CEMADEN72 = maior estação com 3/3 dias. None = dia não avaliável.
    """
    hoje, amanha = ana.get(dia), ana.get(dia + timedelta(days=1))
    if hoje is None or amanha is None:
        return None
    chuva48 = hoje + amanha
    vespera = dia - timedelta(days=1)
    solo30, n30 = soma_janela(ana, vespera, 30)
    solo15, n15 = soma_janela(ana, vespera, 15)
    if n30 < 27 or n15 < 13:
        return None
    cem72 = None
    for serie in cemaden.values():
        soma, conta = soma_janela(serie, vespera, 3)
        if conta == 3 and (cem72 is None or soma > cem72):
            cem72 = soma
    nivel_chuva = sum(1 for lim in (10.0, 30.0, 60.0) if chuva48 >= lim * fator)
    bonus = 0
    if not condicional or chuva48 >= 10.0 * fator:
        if solo30 > 300.0 * fator or solo15 > 150.0 * fator:
            bonus += 1
        if cem72 is not None and cem72 >= 30.0 * fator:
            bonus += 1
    return {"data": dia, "nivel_chuva": nivel_chuva,
            "nivel_alagamento": min(3, nivel_chuva + bonus),
            "tem_cem72": cem72 is not None}


def hindcast(ana, cemaden, fator=1.0, condicional=True):
    dias, dia = [], date(2019, 1, 1)
    while dia <= date(2026, 12, 31):
        nivel = nivel_dia(dia, ana, cemaden, fator, condicional)
        if nivel is not None:
            dias.append(nivel)
        dia += timedelta(days=1)
    return dias


def frequencia_cores(dias, campo):
    conta = Counter(d[campo] for d in dias)
    total = len(dias)
    return {cor: {"dias": conta[i], "pct": round(100 * conta[i] / total, 2)}
            for i, cor in enumerate(CORES)}


def matriz(dias, eventos):
    datas = {date.fromisoformat(e["data"]) for e in eventos}
    tp = fp = fn = tn = 0
    for d in dias:
        observado = d["data"] in datas or d["data"] + timedelta(days=1) in datas
        previsto = d["nivel_alagamento"] >= 2
        if previsto and observado:
            tp += 1
        elif previsto:
            fp += 1
        elif observado:
            fn += 1
        else:
            tn += 1
    return metricas_matriz(tp, fp, fn, tn)


# ---------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--saida", default=str(RAIZ / "saida-artigo"),
                    help="pasta de saída (padrão: saida-artigo/ na raiz do repo)")
    args = ap.parse_args()
    pasta = Path(args.saida)
    if not pasta.is_absolute():
        pasta = (Path.cwd() / pasta).resolve()
    pasta.mkdir(parents=True, exist_ok=True)

    validacao, chuva, cemaden_json = (carregar(r) for r in ENTRADAS)
    conf = Conferencia()
    gerados = []

    ana = serie_ana(chuva)
    cemaden = {nome: {date.fromisoformat(r[0]): r[1] for r in est["serie_diaria"]}
               for nome, est in cemaden_json["estacoes"].items()}
    qc = validacao["qc"]
    impactos = qc["impactos_antes_depois"]
    hind = validacao["hindcast_semaforo"]

    # ---- 1. QC antes/depois (recalculado de chuva.json) -------------------
    publicada = impactos["sequencia_seca_ana"]["publicada_snapshot_chuva"]
    ini_susp = date.fromisoformat(publicada["inicio"])
    suspeito = {ini_susp + timedelta(days=i) for i in range(publicada["dias"])}
    seca_com = maior_sequencia_seca(chuva)
    seca_sem = maior_sequencia_seca(chuva, suspeito)
    conf.conferir("qc.sequencia_seca.com_periodo_suspeito.dias", seca_com["dias"],
                  impactos["sequencia_seca_ana"]["recalculada_com_periodo_suspeito"]["dias"])
    conf.conferir("qc.sequencia_seca.sem_periodo_suspeito.dias", seca_sem["dias"],
                  impactos["sequencia_seca_ana"]["recalculada_sem_periodo_suspeito"]["dias"])
    conf.conferir("qc.sequencia_seca.sem_periodo_suspeito.inicio", seca_sem["inicio"],
                  impactos["sequencia_seca_ana"]["recalculada_sem_periodo_suspeito"]["inicio"])
    conf.conferir("chuva.sequencia_seca_snapshot.dias", chuva["sequencia_seca"]["dias"],
                  publicada["dias"])

    clim_pub = impactos["climatologia_out_nov_ana"]
    linhas_ano = []
    for ano in range(2019, 2027):
        valores = [v for d, v in chuva["serie_diaria"]
                   if d[:4] == str(ano) and d[5:7] in ("10", "11") and v is not None]
        total = round(sum(valores), 1)
        linhas_ano.append([ano, total, len(valores), "recalculado: data/chuva.json"])
        conf.conferir(f"qc.climatologia_out_nov.{ano}.total_mm", total,
                      clim_pub["por_ano"][str(ano)]["total_mm"], tol=0.05)
        conf.conferir(f"qc.climatologia_out_nov.{ano}.dias_com_leitura", len(valores),
                      clim_pub["por_ano"][str(ano)]["dias_com_leitura"])
    totais = [l[1] for l in linhas_ano]
    normal_out_nov = round(sum(n["precipitacao_mm"] for n in chuva["normais"]
                               if n["mes"] in (10, 11)), 1)
    clim = {
        "media_com_2019_mm": round(statistics.mean(totais), 1),
        "mediana_com_2019_mm": round(statistics.median(totais), 1),
        "media_sem_2019_mm": round(statistics.mean(totais[1:]), 1),
        "mediana_sem_2019_mm": round(statistics.median(totais[1:]), 1),
        "normal_modelo_out_mais_nov_mm": normal_out_nov,
    }
    for chave, valor in clim.items():
        conf.conferir(f"qc.climatologia_out_nov.{chave}", valor, clim_pub[chave], tol=0.05)
    gerados.append(escrever_csv(
        pasta, "02_qc_climatologia_out_nov_por_ano.csv",
        ["ano", "total_out_nov_mm", "dias_com_leitura", "origem"], linhas_ano))

    era5_ad = impactos["era5_x_ana_antes_depois"]
    linhas_qc = [
        ["sequencia_seca_ana", "com_periodo_suspeito_publicada",
         f"{seca_com['dias']} dias ({seca_com['inicio']} a {seca_com['fim']})",
         "recalculado: data/chuva.json serie_diaria"],
        ["sequencia_seca_ana", "sem_periodo_suspeito_set_nov_2019",
         f"{seca_sem['dias']} dias ({seca_sem['inicio']} a {seca_sem['fim']})",
         "recalculado: data/chuva.json, período suspeito tratado como sem leitura"],
        ["climatologia_out_nov_ana", "media_com_2019_mm", clim["media_com_2019_mm"],
         "recalculado: data/chuva.json"],
        ["climatologia_out_nov_ana", "mediana_com_2019_mm", clim["mediana_com_2019_mm"],
         "recalculado: data/chuva.json"],
        ["climatologia_out_nov_ana", "media_sem_2019_mm", clim["media_sem_2019_mm"],
         "recalculado: data/chuva.json"],
        ["climatologia_out_nov_ana", "mediana_sem_2019_mm", clim["mediana_sem_2019_mm"],
         "recalculado: data/chuva.json"],
        ["climatologia_out_nov_ana", "normal_modelo_out_mais_nov_mm",
         clim["normal_modelo_out_mais_nov_mm"],
         "data/chuva.json normais (Climate-Data.org 1991-2021, modelo)"],
        ["acumulado_2019_ana", "total_observado_mm",
         impactos["acumulado_2019_ana"]["total_observado_mm"],
         "transcrito: data/validacao.json qc.impactos_antes_depois"],
        ["acumulado_2019_ana", "era5_no_periodo_suspeito_mm",
         impactos["acumulado_2019_ana"]["era5_no_periodo_suspeito_mm"],
         "transcrito: data/validacao.json (ordem de grandeza, não é correção)"],
    ]
    for rotulo, chave in [("com_periodo_suspeito", "com_periodo_suspeito"),
                          ("sem_periodo_suspeito", "sem_periodo_suspeito")]:
        m = era5_ad[chave]
        linhas_qc.append(["era5_x_ana_diario", rotulo,
                          f"n={m['n']}; vies={m['vies_modelo_menos_observado']} mm/dia; "
                          f"MAE={m['mae']}; RMSE={m['rmse']}; r={m['correlacao_pearson']}",
                          "transcrito: data/validacao.json qc.impactos_antes_depois"])
    gerados.append(escrever_csv(pasta, "01_qc_antes_depois.csv",
                                ["indicador", "cenario", "valor", "origem"], linhas_qc))

    # Tabelas de QC por estação: transcritas do agregado.
    gerados.append(escrever_csv(
        pasta, "03_qc_periodos_suspeitos_razao_mensal.csv",
        ["estacao", "direcao", "mes_inicio", "mes_fim", "meses",
         "total_estacao_mm", "total_referencia_mm", "razao_periodo", "origem"],
        [[p["estacao"], p["direcao"], p["mes_inicio"], p["mes_fim"], p["meses"],
          p["total_estacao_mm"], p["total_referencia_mm"], p["razao_periodo"],
          "transcrito: data/validacao.json qc"] for p in qc["periodos_suspeitos_razao_mensal"]]))
    gerados.append(escrever_csv(
        pasta, "03b_qc_sequencias_secas_longas.csv",
        ["estacao", "inicio", "fim", "dias_zero_consecutivos", "suspeita", "origem"],
        [[s["estacao"], s["inicio"], s["fim"], s["dias_zero_consecutivos"],
          str(s["suspeita"]).lower(), "transcrito: data/validacao.json qc"]
         for s in qc["sequencias_secas_longas"]]))
    gerados.append(escrever_csv(
        pasta, "03c_qc_lacunas.csv", ["estacao", "inicio", "fim", "dias", "origem"],
        [[l["estacao"], l["inicio"], l["fim"], l["dias"],
          "transcrito: data/validacao.json qc"] for l in qc["lacunas"]]))

    # ---- 2. Hindcast (recalculado de chuva.json + cemaden.json) -----------
    eventos = hind["eventos"]["eventos_datados_na_matriz"]
    dias = hindcast(ana, cemaden)
    conf.conferir("hindcast.dias_avaliaveis", len(dias), hind["dias_avaliaveis"])
    conf.conferir("hindcast.periodo_inicio", dias[0]["data"].isoformat(),
                  hind["periodo"].split(" a ")[0])
    conf.conferir("hindcast.periodo_fim", dias[-1]["data"].isoformat(),
                  hind["periodo"].split(" a ")[1])
    conf.conferir("hindcast.dias_com_cemaden72",
                  sum(1 for d in dias if d["tem_cem72"]), hind["dias_com_cemaden72"])

    freq_chuva = frequencia_cores(dias, "nivel_chuva")
    freq_alag = frequencia_cores(dias, "nivel_alagamento")
    linhas_freq = []
    for campo, freq, publicado in [("chuva", freq_chuva, hind["chuva_pct_por_cor"]),
                                   ("alagamento", freq_alag, hind["alagamento_pct_por_cor"])]:
        for cor in CORES:
            linhas_freq.append([campo, cor, freq[cor]["dias"], freq[cor]["pct"],
                                "recalculado: data/chuva.json + data/cemaden.json"])
            conf.conferir(f"hindcast.frequencia.{campo}.{cor}.dias",
                          freq[cor]["dias"], publicado[cor]["dias"])
            conf.conferir(f"hindcast.frequencia.{campo}.{cor}.pct",
                          freq[cor]["pct"], publicado[cor]["pct"], tol=0.01)
    gerados.append(escrever_csv(
        pasta, "04_hindcast_frequencia_por_cor.csv",
        ["nivel", "cor", "dias", "pct_dias_avaliaveis", "origem"], linhas_freq))

    linhas_ano_hind = []
    for ano in range(2019, 2027):
        do_ano = [d for d in dias if d["data"].year == ano]
        freq = frequencia_cores(do_ano, "nivel_alagamento")
        pub = hind["alagamento_por_ano"][str(ano)]
        conf.conferir(f"hindcast.alagamento_por_ano.{ano}.dias_avaliaveis",
                      len(do_ano), pub["dias_avaliaveis"])
        for cor in CORES:
            linhas_ano_hind.append([ano, cor, freq[cor]["dias"], freq[cor]["pct"],
                                    len(do_ano)])
            conf.conferir(f"hindcast.alagamento_por_ano.{ano}.{cor}.dias",
                          freq[cor]["dias"], pub["alagamento_pct_por_cor"][cor]["dias"])
    gerados.append(escrever_csv(
        pasta, "04b_hindcast_alagamento_por_ano.csv",
        ["ano", "cor", "dias", "pct_do_ano", "dias_avaliaveis_no_ano"], linhas_ano_hind))

    mat = matriz(dias, eventos)
    pub_mat = hind["matriz_confusao_nivel_maior_igual_2"]
    for chave, pub_chave in [("tp", "tp"), ("fp", "fp"), ("fn", "fn"), ("tn", "tn"),
                             ("pod", "pod_probabilidade_deteccao"),
                             ("far", "far_razao_falso_alarme"),
                             ("csi", "csi_indice_sucesso_critico"),
                             ("pofd", "pofd_prob_falso_alarme_dia_sem_evento"),
                             ("vies_frequencia", "vies_frequencia_alertas_sobre_eventos")]:
        conf.conferir(f"hindcast.matriz.{chave}", mat[chave], pub_mat[pub_chave], tol=0.001)
    conf.conferir("hindcast.matriz.pod_ic95_min", mat["pod_ic95"][0],
                  pub_mat["pod_ic95_wilson"][0], tol=0.001)
    conf.conferir("hindcast.matriz.far_ic95_max", mat["far_ic95"][1],
                  pub_mat["far_ic95_wilson"][1], tol=0.001)
    gerados.append(escrever_csv(
        pasta, "05_hindcast_matriz_pod_far_csi.csv",
        ["limiar_alerta", "tp", "fp", "fn", "tn", "pod", "pod_ic95_min", "pod_ic95_max",
         "far", "far_ic95_min", "far_ic95_max", "csi", "pofd", "vies_frequencia",
         "eventos_datados", "janelas_de_evento", "origem"],
        [["nivel_alagamento>=2 (laranja+)", mat["tp"], mat["fp"], mat["fn"], mat["tn"],
          mat["pod"], mat["pod_ic95"][0], mat["pod_ic95"][1], mat["far"],
          mat["far_ic95"][0], mat["far_ic95"][1], mat["csi"], mat["pofd"],
          mat["vies_frequencia"], len(eventos), mat["tp"] + mat["fn"],
          "recalculado: data/chuva.json + data/cemaden.json; eventos de data/validacao.json"]]))

    linhas_sens = []
    for rotulo, fator in [("limiares_menos_15pct", 0.85), ("limiares_v18", 1.0),
                          ("limiares_mais_15pct", 1.15)]:
        dias_f = dias if fator == 1.0 else hindcast(ana, cemaden, fator)
        freq_f = frequencia_cores(dias_f, "nivel_alagamento")
        mat_f = matriz(dias_f, eventos)
        pub = hind["sensibilidade_limiares"][rotulo]
        for cor in CORES:
            conf.conferir(f"hindcast.sensibilidade.{rotulo}.{cor}.dias",
                          freq_f[cor]["dias"], pub["alagamento_pct_por_cor"][cor]["dias"])
        conf.conferir(f"hindcast.sensibilidade.{rotulo}.fp", mat_f["fp"],
                      pub["matriz_nivel_maior_igual_2"]["fp"])
        conf.conferir(f"hindcast.sensibilidade.{rotulo}.csi", mat_f["csi"],
                      pub["matriz_nivel_maior_igual_2"]["csi_indice_sucesso_critico"],
                      tol=0.001)
        linhas_sens.append([
            rotulo, fator, ";".join(str(round(l * fator, 1)) for l in (10, 30, 60)),
            round(300 * fator), round(150 * fator), round(30 * fator, 1),
            round(10 * fator, 1),
            *[freq_f[c]["dias"] for c in CORES], *[freq_f[c]["pct"] for c in CORES],
            round(freq_f["laranja"]["pct"] + freq_f["vermelho"]["pct"], 2),
            mat_f["tp"], mat_f["fp"], mat_f["fn"], mat_f["tn"], mat_f["pod"],
            mat_f["far"], mat_f["csi"]])
    gerados.append(escrever_csv(
        pasta, "06_hindcast_sensibilidade_limiares.csv",
        ["cenario", "fator", "limiares_chuva48_mm", "solo30_mm", "solo15_mm",
         "cem72_mm", "piso_chuva_relevante_mm", "dias_verde", "dias_amarelo",
         "dias_laranja", "dias_vermelho", "pct_verde", "pct_amarelo", "pct_laranja",
         "pct_vermelho", "pct_laranja_ou_mais", "tp", "fp", "fn", "tn", "pod",
         "far", "csi"], linhas_sens))

    dias_sem_piso = hindcast(ana, cemaden, condicional=False)
    laranja_com = sum(1 for d in dias if d["nivel_alagamento"] >= 2)
    laranja_sem = sum(1 for d in dias_sem_piso if d["nivel_alagamento"] >= 2)
    efeito = hind["efeito_da_condicao_v18"]
    conf.conferir("hindcast.efeito_piso.laranja_com_condicao", laranja_com,
                  efeito["dias_laranja_ou_mais_com_condicao"])
    conf.conferir("hindcast.efeito_piso.laranja_sem_condicao", laranja_sem,
                  efeito["dias_laranja_ou_mais_sem_condicao_contrafactual"])
    conf.conferir("hindcast.efeito_piso.dias_impedidos", laranja_sem - laranja_com,
                  efeito["dias_secos_que_a_condicao_impediu_de_subir"])

    regra = hind["regra_aplicada"]
    gerados.append(escrever_csv(
        pasta, "10_regra_semaforo.csv", ["componente", "regra", "origem"],
        [["nivel_chuva", f"chuva48 >= {regra['chuva48_limiares_mm'][0]:g} mm amarelo; "
          f">= {regra['chuva48_limiares_mm'][1]:g} mm laranja; "
          f">= {regra['chuva48_limiares_mm'][2]:g} mm vermelho", "data/validacao.json"],
         ["bonus_solo", regra["bonus_solo"], "data/validacao.json"],
         ["bonus_cemaden", regra["bonus_cemaden"], "data/validacao.json"],
         ["condicao_v18_piso", regra["condicao_v18"], "data/validacao.json"],
         ["nao_aplicado_no_hindcast", regra["nao_aplicado"], "data/validacao.json"],
         ["efeito_do_piso_recalculado",
          f"laranja+ com piso={laranja_com} dias; sem piso (contrafactual)={laranja_sem}; "
          f"dias secos impedidos de subir={laranja_sem - laranja_com}",
          "recalculado: data/chuva.json + data/cemaden.json"]]))
    gerados.append(escrever_csv(
        pasta, "11_eventos_hindcast.csv", ["data", "tipo", "fonte", "origem"],
        [[e["data"], e["tipo"], e["fonte"],
          "transcrito: data/validacao.json hindcast_semaforo.eventos"]
         for e in eventos]))

    # ---- 3. ERA5 x ANA (transcrito; categórico recalculado das contagens) -
    era5 = validacao["era5_x_ana"]
    def linha_metricas(rotulo, m, origem):
        ic = m.get("ic95_correlacao_fisher") or [None, None]
        return [rotulo, m["n"], m["media_modelo"], m["media_observado"],
                m["vies_modelo_menos_observado"], m["vies_relativo_pct"], m["mae"],
                m["rmse"], m["correlacao_pearson"], ic[0], ic[1], origem]
    cab_metricas = ["recorte", "n", "media_modelo_mm", "media_observado_mm",
                    "vies_mm", "vies_relativo_pct", "mae_mm", "rmse_mm",
                    "correlacao_pearson", "ic95_fisher_min", "ic95_fisher_max", "origem"]
    origem_era5 = "transcrito: data/validacao.json era5_x_ana (série ERA5 fora dos 3 JSON)"
    gerados.append(escrever_csv(pasta, "07_era5_x_ana_resumo.csv", cab_metricas, [
        linha_metricas("diario", era5["diario"], origem_era5),
        linha_metricas("diario_sem_ana_suspeito_set_nov_2019",
                       era5["diario_sem_ana_suspeito_set_nov_2019"], origem_era5),
        linha_metricas("diario_so_ana_com_77_ou_mais_leituras",
                       era5["diario_so_ana_com_77_ou_mais_leituras"], origem_era5),
        linha_metricas("mensal", era5["mensal"], origem_era5)]))
    gerados.append(escrever_csv(pasta, "08_era5_x_ana_por_ano.csv", cab_metricas,
                                [linha_metricas(ano, m, origem_era5)
                                 for ano, m in sorted(era5["diario_por_ano"].items())]))
    gerados.append(escrever_csv(
        pasta, "08b_era5_x_ana_por_faixa_ana.csv",
        ["faixa_ana_mm_dia"] + cab_metricas[1:],
        [linha_metricas(f["faixa"], f, origem_era5) for f in era5["diario_por_faixa_ana"]]))
    linhas_cat = []
    for c in era5["diario_categorico"]:
        m = metricas_matriz(c["tp"], c["fp"], c["fn"], c["tn"])
        for chave in ("pod", "far", "csi"):
            conf.conferir(f"era5.categorico.limiar_{c['limiar_mm']}.{chave}",
                          m[chave], c[chave], tol=0.001)
        linhas_cat.append([c["limiar_mm"], c["tp"], c["fp"], c["fn"], c["tn"],
                           m["pod"], m["far"], m["csi"],
                           "contagens transcritas de data/validacao.json; "
                           "POD/FAR/CSI recalculados das contagens"])
    gerados.append(escrever_csv(
        pasta, "08c_era5_x_ana_categorico.csv",
        ["limiar_mm", "tp", "fp", "fn", "tn", "pod", "far", "csi", "origem"], linhas_cat))

    # ---- 4. Defluência x vazão: correlação bruta e pré-branqueada ---------
    defl = validacao["defluencia_x_vazao"]
    linhas_defl = []
    for d in defl["por_defasagem"]:
        linha = [d["defasagem_dias"]]
        for chave in ("bruta", "pre_branqueada_ar1",
                      "bruta_com_vertimento_montante", "bruta_sem_vertimento_montante"):
            m = d[chave]
            linha += [m["r"], m["n"], m["ic95_fisher"][0], m["ic95_fisher"][1]]
        linha.append("transcrito: data/validacao.json defluencia_x_vazao "
                     "(séries ONS/ANA fora dos 3 JSON)")
        linhas_defl.append(linha)
    gerados.append(escrever_csv(
        pasta, "09_defluencia_x_vazao_correlacao.csv",
        ["defasagem_dias", "r_bruta", "n_bruta", "ic95_bruta_min", "ic95_bruta_max",
         "r_pre_branqueada_ar1", "n_pre_branqueada", "ic95_pre_min", "ic95_pre_max",
         "r_bruta_com_vertimento", "n_com_vertimento", "ic95_com_min", "ic95_com_max",
         "r_bruta_sem_vertimento", "n_sem_vertimento", "ic95_sem_min", "ic95_sem_max",
         "origem"], linhas_defl))
    maior_bruta = max(defl["por_defasagem"], key=lambda d: d["bruta"]["r"])
    maior_pre = max(defl["por_defasagem"], key=lambda d: d["pre_branqueada_ar1"]["r"])
    conf.conferir("defluencia.defasagem_maior_r_bruta", maior_bruta["defasagem_dias"],
                  defl["defasagem_maior_r_bruta"])
    conf.conferir("defluencia.defasagem_maior_r_pre_branqueada",
                  maior_pre["defasagem_dias"], defl["defasagem_maior_r_pre_branqueada"])

    # ---- 5. Figuras SVG ----------------------------------------------------
    gerados.append(svg_barras(
        pasta, "fig1_qc_climatologia_out_nov.svg",
        "QC: chuva out+nov ANA por ano (antes/depois do período suspeito)",
        f"2019 = período suspeito set–nov; média com 2019 {clim['media_com_2019_mm']:g} mm, "
        f"sem 2019 {clim['media_sem_2019_mm']:g} mm",
        [str(l[0]) for l in linhas_ano],
        [("", [l[1] for l in linhas_ano], None)],
        unidade=" mm", linha_ref=clim["normal_modelo_out_mais_nov_mm"],
        rotulo_ref="normal modelo out+nov",
        cores_series=["#c62828"] + ["#1565c0"] * 7))
    gerados.append(svg_barras(
        pasta, "fig2_hindcast_frequencia_por_cor.svg",
        "Hindcast do semáforo: frequência por cor (2019–2026)",
        f"{len(dias)} dias avaliáveis; chuva48 = ANA observada (proxy perfeita declarada)",
        CORES,
        [("nível chuva", [freq_chuva[c]["pct"] for c in CORES], "#1565c0"),
         ("nível alagamento", [freq_alag[c]["pct"] for c in CORES], "#ef6c00")],
        unidade="%"))
    gerados.append(svg_barras(
        pasta, "fig3_hindcast_sensibilidade.svg",
        "Sensibilidade aos limiares: laranja+ e CSI",
        "fator aplicado a chuva48/solo/CEMADEN/piso; 4 eventos datados (8 janelas)",
        ["x0,85", "x1,00 (v1.8)", "x1,15"],
        [("laranja+ (% dias)", [l[15] for l in linhas_sens], "#ef6c00"),
         ("CSI x100", [round(l[22] * 100, 1) for l in linhas_sens], "#2e7d32")],
        unidade=""))
    faixas = era5["diario_por_faixa_ana"]
    gerados.append(svg_barras(
        pasta, "fig4_era5_x_ana_por_faixa.svg",
        "ERA5 x ANA diário: média do modelo x média observada por faixa da ANA",
        f"n={era5['diario']['n']}; viés {era5['diario']['vies_modelo_menos_observado']} mm/dia; "
        f"r={era5['diario']['correlacao_pearson']} (agregado de validacao.json)",
        [f["faixa"] for f in faixas],
        [("ERA5 (modelo)", [f["media_modelo"] for f in faixas], "#6a1b9a"),
         ("ANA (observado)", [f["media_observado"] for f in faixas], "#1565c0")],
        unidade=" mm"))
    gerados.append(svg_linhas(
        pasta, "fig5_defluencia_x_vazao_correlacao.svg",
        "Defluência de montante x vazão ANA: r por defasagem",
        f"pré-branqueamento AR(1) phi={defl['phi_ar1_defluencia']} na defluência, "
        "aplicado às duas séries; barras = IC95 Fisher",
        [str(d["defasagem_dias"]) for d in defl["por_defasagem"]],
        [("r bruta", [d["bruta"]["r"] for d in defl["por_defasagem"]], "#1565c0",
          [d["bruta"]["ic95_fisher"] for d in defl["por_defasagem"]]),
         ("r pré-branqueada AR(1)",
          [d["pre_branqueada_ar1"]["r"] for d in defl["por_defasagem"]], "#c62828",
          [d["pre_branqueada_ar1"]["ic95_fisher"] for d in defl["por_defasagem"]])]))
    gerados.append(svg_regra_semaforo(pasta, "fig6_regra_semaforo.svg", regra, efeito))

    # ---- 6. Conferência, README e manifesto -------------------------------
    gerados.append(escrever_csv(
        pasta, "conferencia.csv",
        ["item", "recalculado_ou_derivado", "publicado_validacao_json",
         "diferenca_abs", "status"], conf.linhas))

    readme = f"""# Saída do artigo — reprodução a partir dos JSON versionados

Gerado por `scripts/reproduzir_artigo.py` (somente biblioteca padrão) a partir
de `data/validacao.json`, `data/chuva.json` e `data/cemaden.json`
(hashes SHA-256 em `manifesto.json`). Versão da ferramenta nos insumos:
{validacao['meta'].get('versao_ferramenta', '?')}.

## Origem de cada tabela

- **Recalculadas da série bruta dos snapshots** (`chuva.json` + `cemaden.json`):
  `01`/`02` (QC sequência seca e climatologia out+nov), `04`/`04b` (frequência
  por cor), `05` (matriz POD/FAR/CSI), `06` (sensibilidade), `10` (efeito do
  piso v1.8) e figuras 1, 2, 3 e 6.
- **Transcritas do agregado em `validacao.json`** (a série bruta de ERA5,
  defluência ONS e vazão ANA não está nos três JSON de entrada):
  `03*` (QC por estação), `07`/`08`/`08b` (ERA5 x ANA), `09` (correlação
  bruta e pré-branqueada) e figuras 4 e 5. Em `08c`, POD/FAR/CSI são
  recalculados das contagens tp/fp/fn transcritas.
- `conferencia.csv`: cada valor recalculado/derivado contra o publicado em
  `validacao.json` ({len(conf.linhas)} itens, {len(conf.divergencias)} divergências).

## Limitações (declaradas em validacao.json)

"""
    readme += "\n".join(f"- {item}" for item in validacao["meta"]["limitacoes"])
    readme += "\n\n## Conclusões publicadas\n\n"
    readme += "\n".join(f"- {item}" for item in validacao["conclusoes"]) + "\n"
    (pasta / "README.md").write_text(readme, encoding="utf-8")
    gerados.append("README.md")

    manifesto = {
        "script": "scripts/reproduzir_artigo.py",
        "script_sha256": sha256(Path(__file__).resolve()),
        "comando": "python3 scripts/reproduzir_artigo.py --saida " + str(pasta),
        "versao_ferramenta_insumos": validacao["meta"].get("versao_ferramenta"),
        "insumos": {rel: {"sha256": sha256(RAIZ / rel),
                          "bytes": (RAIZ / rel).stat().st_size,
                          "gerado_em": carregar(rel).get("meta", {}).get("gerado_em")}
                    for rel in ENTRADAS},
        "saidas": {nome: {"sha256": sha256(pasta / nome),
                          "bytes": (pasta / nome).stat().st_size}
                   for nome in sorted(gerados)},
        "conferencia": {"itens": len(conf.linhas),
                        "divergencias": len(conf.divergencias),
                        "arquivo": "conferencia.csv"},
        "nota": "manifesto.json não inclui o próprio hash; hashes das saídas "
                "cobrem CSVs, SVGs, README.md e conferencia.csv.",
    }
    (pasta / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"saida: {pasta}")
    for nome in sorted(gerados) + ["manifesto.json"]:
        print(f"  {nome}")
    print(f"conferencia: {len(conf.linhas)} itens, "
          f"{len(conf.divergencias)} divergencias contra data/validacao.json")
    print(f"hindcast recalculado: {len(dias)} dias avaliaveis, "
          f"matriz tp={mat['tp']} fp={mat['fp']} fn={mat['fn']} tn={mat['tn']}, "
          f"POD={mat['pod']} FAR={mat['far']} CSI={mat['csi']}")
    if conf.divergencias:
        for linha in conf.divergencias:
            print("DIVERGE:", linha, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
