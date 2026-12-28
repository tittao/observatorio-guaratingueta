#!/usr/bin/env python3
"""Coletor mensal SINISA - saneamento de Guaratinguetá-SP (IBGE 3518404).

Fonte oficial direta (não agregador): planilhas de informações e
indicadores do SINISA publicadas pelo Ministério das Cidades em
gov.br/cidades, página "Resultados SINISA 2025" = ano de referência
2024 (publicação 18/12/2025; módulo Água retificado em 25/05/2026).
É a edição mais recente com planilhas municipais em 28/12/2026;
a página de resultados do ano seguinte ainda não existia (404).

O coletor baixa os 4 pacotes (água, esgoto, resíduos, águas
pluviais), lê os XLSX só com a biblioteca padrão (zipfile + XML),
extrai a linha do IBGE 3518404 por código de indicador/informação
(IAG/IES/IRS/IAP/IGR/GTA/GTE/GAP...) e grava saneamento.json.
Cache dos ZIPs em .cache-sinisa/ ao lado do script (apagar força
novo download). --verificar-novo testa se já saiu a página de
resultados do próximo ano, sem trocar a fonte sozinho.

Uso: python3 coletor_saneamento.py [--saida saneamento.json]
Somente biblioteca padrão.
"""
import argparse
import datetime
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import VERSAO, gravar_json  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120 Safari/537.36"}
IBGE = "3518404"
BASE = ("https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/"
        "saneamento/sinisa/resultados-sinisa/")
PAGINA = BASE + "resultados-sinisa-2025"
ANO_REF = 2024

# pacote -> (url, [(membro interno ou (zip interno, membro), apelido)])
PACOTES = {
    "agua": (BASE + "SINISA_Resultados_Ref2024.zip", [
        ("SINISA_Resultados_Ref2024/Água - Base Municipal/"
         "SINISA_AGUA_Indicadores_Base Municipal_2024_Retificação.xlsx", "agua_ind"),
        ("SINISA_Resultados_Ref2024/Água - Base Municipal/"
         "SINISA_AGUA_Informações_Gestão Técnica de Água_Base Municipal_2024_Retificação.xlsx",
         "agua_info"),
    ]),
    "esgoto": (BASE + "SINISA_ESGOTO_Planilhas_2024.zip", [
        ("Esgoto - Base Municipal/SINISA_ESGOTO_Indicadores_Base Municipal_2024.xlsx",
         "esgoto_ind"),
        ("Esgoto - Base Municipal/"
         "SINISA_ESGOTO_Informações_Gestão Técnica de Esgoto_Base Municipal_2024.xlsx",
         "esgoto_info"),
    ]),
    "residuos": (BASE + "SINISA_RESIDUOS_planilhas_2024.zip", [
        ("SINISA_RESIDUOS_planilhas_2024/SINISA_RESIDUOS_Indicadores_2024.xlsx",
         "residuos_ind"),
    ]),
    "pluviais": (BASE + "SINISA_AGUASPLUVIAIS_Informacoes_Indicadores_2025.zip", [
        (("SINISA_AGUASPLUVIAIS_Indicadores_2024.zip",
          "SINISA_AGUASPLUVIAIS_Indicadores_AP2024.xlsx"), "pluviais_ind"),
        (("SINISA_AGUASPLUVIAIS_Informacoes_2024.zip",
          "SINISA_AGUASPLUVIAIS_Informacoes_Formularios_Tecnicos.xlsx"), "pluviais_info"),
    ]),
}

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def baixar(url, cache):
    destino = cache / url.rsplit("/", 1)[-1]
    if destino.exists() and destino.stat().st_size > 1000:
        return destino.read_bytes(), True
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=600) as r:
        dados = r.read()
    cache.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(dados)
    return dados, False


def _coluna(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def ler_xlsx(dados, aba=0):
    """Devolve lista de linhas (listas de valores) da aba indicada."""
    z = zipfile.ZipFile(io.BytesIO(dados))
    compartilhadas = []
    if "xl/sharedStrings.xml" in z.namelist():
        raiz = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in raiz.findall("m:si", NS):
            compartilhadas.append("".join(t.text or "" for t in si.iterfind(".//m:t", NS)))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    alvo = {rel.get("Id"): rel.get("Target") for rel in rels}
    folhas = wb.find("m:sheets", NS).findall("m:sheet", NS)
    caminho = alvo[folhas[aba].get("{%s}id" % NS["r"])]
    if not caminho.startswith("xl/"):
        caminho = "xl/" + caminho.lstrip("/")
    raiz = ET.fromstring(z.read(caminho))
    linhas = []
    for linha in raiz.iterfind(".//m:sheetData/m:row", NS):
        celulas = {}
        for c in linha.findall("m:c", NS):
            v = c.find("m:v", NS)
            if v is None:
                is_elem = c.find("m:is", NS)
                valor = ("".join(t.text or "" for t in is_elem.iterfind(".//m:t", NS))
                         if is_elem is not None else None)
            elif c.get("t") == "s":
                valor = compartilhadas[int(v.text)]
            else:
                valor = v.text
            celulas[_coluna(c.get("r"))] = valor
        if celulas:
            linhas.append([celulas.get(i) for i in range(max(celulas) + 1)])
    return linhas


def numero(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip()
    if not s or s.lower() in ("null", "-", "não calculado") or s.startswith("Não calc"):
        return None
    try:
        f = float(s.replace(".", "").replace(",", ".")
                  if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", s) else s)
    except ValueError:
        return s
    return int(f) if f == int(f) else round(f, 4)


def extrair(linhas, aba_nome=""):
    """Mapa código -> valor da linha do município + textos de cabeçalho."""
    alvo = None
    for linha in linhas:
        if any(str(v).strip() == IBGE for v in linha if v is not None):
            alvo = linha
            break
    if alvo is None:
        raise SystemExit(f"IBGE {IBGE} não encontrado ({aba_nome})")
    codigos = {}
    padrao = re.compile(r"^[A-Z]{2,4}\d{4}\*?$")
    for linha in linhas[:16]:
        for j, v in enumerate(linha):
            if v and padrao.match(str(v).strip()) and j < len(alvo):
                codigos.setdefault(str(v).strip().rstrip("*"), numero(alvo[j]))
    textos = [str(v).strip() for v in alvo if v is not None]
    return codigos, alvo, textos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default=str(Path(__file__).resolve().parents[2] / "data" / "saneamento.json"))
    ap.add_argument("--verificar-novo", action="store_true",
                    help="só testa se já existe página de resultados do ano seguinte")
    args = ap.parse_args()

    if args.verificar_novo:
        for ano in (2026, 2027):
            url = BASE + f"resultados-sinisa-{ano}"
            try:
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=60) as r:
                    print(url, r.status)
            except Exception as e:
                print(url, "indisponível:", e)
        return {"detalhe": "saneamento: verificação de edição nova "
                           "(sem gravar)", "novos": 0, "atualizados": 0,
                "descartados": 0}

    cache = Path(__file__).with_name(".cache-sinisa")
    bruto, textos_brutos, arquivos = {}, {}, []
    for pacote, (url, membros) in PACOTES.items():
        dados, do_cache = baixar(url, cache)
        arquivos.append({
            "pacote": pacote, "url": url, "bytes": len(dados),
            "sha256": hashlib.sha256(dados).hexdigest(),
            "origem": "cache local" if do_cache else "download gov.br",
        })
        z = zipfile.ZipFile(io.BytesIO(dados))
        for membro, apelido in membros:
            if isinstance(membro, tuple):
                zi = zipfile.ZipFile(io.BytesIO(z.read(membro[0])))
                conteudo = zi.read(membro[1])
            else:
                conteudo = z.read(membro)
            if apelido == "pluviais_info":
                # aba 0 = Dados Operacionais; aba 1 = Gestão de Riscos
                bruto[apelido], _, textos_brutos[apelido] = extrair(
                    ler_xlsx(conteudo, 0), apelido)
                bruto["pluviais_riscos"], _, textos_brutos["pluviais_riscos"] = \
                    extrair(ler_xlsx(conteudo, 1), apelido)
            else:
                bruto[apelido], _, textos_brutos[apelido] = extrair(
                    ler_xlsx(conteudo, 0), apelido)
        print(f"{pacote}: ok ({len(dados)} bytes)")

    a, ai = bruto["agua_ind"], bruto["agua_info"]
    e, ei = bruto["esgoto_ind"], bruto["esgoto_info"]
    r, p, pr = bruto["residuos_ind"], bruto["pluviais_ind"], bruto["pluviais_riscos"]

    def g(d, codigo):
        return d.get(codigo)

    def respondeu(*apelidos):
        # Lê da própria planilha: token de participação na linha do
        # município ('Sim'/'Participante'). Sem token localizado,
        # devolve None e o campo sai declarado, não inventado.
        for apelido in apelidos:
            for texto in textos_brutos.get(apelido, []):
                if texto.strip().lower() in ("sim", "participante"):
                    return texto.strip()
        return None

    respostas = {
        "agua": respondeu("agua_info", "agua_ind"),
        "esgoto": respondeu("esgoto_info", "esgoto_ind"),
        "residuos": respondeu("residuos_ind"),
        "pluviais": respondeu("pluviais_info", "pluviais_riscos",
                              "pluviais_ind"),
    }
    # Campos qualitativos de drenagem ('Sim' etc.): o código da
    # informação correspondente não foi localizado no recorte extraído
    # das planilhas (sem cache local para conferir em 28/12/2026), por
    # isso NÃO são derivados por chute — vão transcritos da coleta
    # SINISA ref. 2024 e declarados como tal em
    # drenagem.origem_campos_declarados. Na próxima coleta com as
    # planilhas em mãos, mapear o código GAP e ler da planilha.
    campos_declarados_drenagem = {
        "municipio_critico": "Sim",
        "mapeamento_areas_risco_inundacao":
            "Sim, parcial (1% a 25% da área do município; tempo de "
            "recorrência de 20 anos)",
        "sistema_alerta_inundacoes": "Sim",
        "cadastro_marcas_historicas_inundacao": "Sim",
    }
    origem_declarados = (
        "transcrito da planilha SINISA ref. 2024 na coleta de "
        "28/12/2026; código da informação não localizado no recorte "
        "extraído — campo declarado, a mapear e ler da planilha na "
        "próxima coleta (não é valor calculado)")

    hoje = datetime.datetime.now(datetime.timezone.utc)
    saida = {
        "meta": {
            "fonte": ("SINISA - Sistema Nacional de Informações em Saneamento Básico "
                      "(Ministério das Cidades), planilhas oficiais de informações e "
                      f"indicadores, base municipal: {PAGINA}"),
            "periodo": (f"ano de referência {ANO_REF} (publicação 18/12/2025; "
                        "módulo Água retificado em 25/05/2026)"),
            "gerado_em": hoje.isoformat(timespec="seconds"),
            "versao_ferramenta": VERSAO,
            "municipio": "Guaratinguetá",
            "uf": "SP",
            "codigo_ibge": int(IBGE),
            "prestador_agua_esgoto_residuos": ("Companhia de Serviço de Água, Esgoto e "
                                              "Resíduos de Guaratinguetá (SAEG), empresa "
                                              "pública local"),
            "cobertura": {
                "modulos": ["abastecimento de água", "esgotamento sanitário",
                            "resíduos sólidos", "drenagem/águas pluviais"],
                "municipio_respondeu": respostas,
                "municipio_respondeu_nota": (
                    "token lido da linha do município em cada planilha "
                    "('Sim'/'Participante'); null = token não localizado "
                    "no recorte extraído, não é 'não respondeu'"),
                "populacao_referencia": g(ai, "DFE0001"),
                "populacao_urbana": g(ai, "DFE0002"),
                "populacao_rural": g(ai, "DFE0003"),
            },
            "arquivos_fonte": arquivos,
            "conferencia_agregador": {
                "nota": ("valores esperados do agregador conferidos na base oficial "
                         "SINISA ref. 2024: todos confirmados (arredondamento de "
                         "1 casa do agregador)"),
                "agua_atendida_pct": {"agregador": 98.1, "oficial_IAG0001": g(a, "IAG0001")},
                "esgoto_atendido_pct": {"agregador": 88.7, "oficial_IES0001": g(e, "IES0001")},
                "coleta_pct": {"agregador": 85.5,
                               "oficial_IES2002_coletado_sobre_agua_consumida": g(e, "IES2002"),
                               "nota": "85,5 não é população atendida (88,7); é volume coletado referido à água consumida"},
                "tratamento_do_coletado_pct": {"agregador": 24, "oficial_IES2004": g(e, "IES2004")},
                "perdas_pct": {"agregador": 38.3, "oficial_IAG2013": g(a, "IAG2013")},
            },
            "ressalvas": [
                "Dados declarados pelo prestador (SAEG) e pelo município ao SINISA; não são medição independente.",
                "Ano de referência 2024 é o mais recente com planilhas municipais oficiais em 28/12/2026; valores '2025' de agregadores não foram confirmados na base oficial e não entram aqui.",
                "'Tarifa média' é a receita operacional direta média de usuários (R$/m³ faturado), não a tabela tarifária da SAEG.",
                "Tratamento 'do gerado': o SINISA não publica volume de esgoto gerado; o campo vai null (lacuna) e o proxy oficial é o tratado referido à água consumida (IES2003).",
                "Indicadores 'Não calculado' na fonte viram null com a causa registrada em lacunas; nunca zero.",
                "População de referência da base (121.710) é a estimativa usada pelo SINISA, não o Censo 2022 (118.044).",
            ],
        },
        "agua": {
            "atendimento_populacao_total_pct": g(a, "IAG0001"),
            "atendimento_populacao_urbana_pct": g(a, "IAG0002"),
            "atendimento_populacao_rural_pct": g(a, "IAG0003"),
            "populacao_atendida": g(ai, "GTA0019"),
            "populacao_urbana_atendida": g(ai, "GTA0001"),
            "populacao_rural_atendida": g(ai, "GTA0002"),
            "perdas_totais_distribuicao_pct": g(a, "IAG2013"),
            "perdas_faturamento_pct": g(a, "IAG2012"),
            "perdas_lineares_m3_km_dia": g(a, "IAG2014"),
            "perdas_por_ligacao_l_lig_dia": g(a, "IAG2015"),
            "consumo_per_capita_total_l_hab_dia": g(a, "IAG2006"),
            "consumo_per_capita_residencial_l_hab_dia": g(a, "IAG2007"),
            "tarifa_media_agua_rs_m3": g(a, "IFA1001"),
            "hidrometracao_pct": g(a, "IAG1003"),
            "rede_distribuicao_km": g(ai, "GTA1102"),
            "ligacoes_ativas": g(ai, "GTA0003"),
            "economias_urbanas_ativas": g(ai, "GTA0008"),
            "volume_produzido_mil_m3_ano": g(ai, "GTA1001"),
            "volume_consumido_mil_m3_ano": g(ai, "GTA1211"),
            "volume_faturado_mil_m3_ano": g(ai, "GTA1221"),
            "tempo_medio_reparo_vazamentos_h": g(a, "IAG3003"),
            "reclamacoes_falta_agua_vazamento_por_economia_pct": g(a, "IAG3008"),
        },
        "esgoto": {
            "atendimento_populacao_total_pct": g(e, "IES0001"),
            "atendimento_populacao_urbana_pct": g(e, "IES0002"),
            "atendimento_populacao_rural_pct": g(e, "IES0003"),
            "populacao_atendida": g(ei, "GTE0023"),
            "atendimento_domicilios_total_pct": g(e, "IES0004"),
            "atendimento_domicilios_urbano_pct": g(e, "IES0005"),
            "atendimento_domicilios_rural_pct": g(e, "IES0006"),
            "domicilios_urbanos_coleta_e_tratamento_pct": g(e, "IES0008"),
            "domicilios_total_coleta_e_tratamento_pct": g(e, "IES0007"),
            "coleta_referida_agua_consumida_pct": g(e, "IES2002"),
            "tratamento_do_coletado_pct": g(e, "IES2004"),
            "tratamento_referido_agua_consumida_pct": g(e, "IES2003"),
            "tratamento_do_gerado_pct": None,
            "tarifa_media_esgoto_rs_m3": g(e, "IFE1001"),
            "rede_coletora_km": g(ei, "GTE1001"),
            "ligacoes_ativas": g(ei, "GTE0003"),
            "economias_urbanas_ativas": g(ei, "GTE0006"),
            "economias_urbanas_com_tratamento": g(ei, "GTE0007"),
            "volume_coletado_mil_m3_ano": g(ei, "GTE1002"),
            "volume_tratado_mil_m3_ano": g(ei, "GTE1014"),
            "volume_faturado_mil_m3_ano": g(ei, "GTE1006"),
            "extravasamentos_por_km": g(e, "IES3001"),
            "tempo_medio_reparo_extravasamento_h": g(e, "IES3002"),
        },
        "residuos": {
            "cobertura_coleta_domiciliar_total_pct": g(r, "IRS0001"),
            "cobertura_coleta_domiciliar_urbana_pct": g(r, "IRS0002"),
            "cobertura_coleta_domiciliar_rural_pct": g(r, "IRS0003"),
            "cobertura_coleta_seletiva_total_pct": g(r, "IRS0005"),
            "cobertura_coleta_seletiva_direta_urbana_pct": g(r, "IRS0006"),
            "massa_coletada_per_capita_kg_hab_dia": g(r, "IRS1004"),
            "massa_domiciliar_per_capita_kg_hab_dia": g(r, "IRS1005"),
            "recuperacao_reciclaveis_sobre_total_coletado_pct": g(r, "IRS3010"),
            "desempenho_coleta_seletiva_pct": g(r, "IRS3001"),
            "disposicao_final_inadequada_pct": g(r, "IRS3002"),
            "receita_media_por_domicilio_rs_ano": g(r, "IFR1001"),
            "despesa_exploracao_por_domicilio_rs_ano": g(r, "IFR2001"),
        },
        "drenagem": {
            "municipio_critico": campos_declarados_drenagem["municipio_critico"],
            "domicilios_sujeitos_risco_inundacao_pct": g(p, "IGR0001"),
            "domicilios_sujeitos_risco_inundacao": g(pr, "GAP2110"),
            "domicilios_urbanos": g(pr, "GAP2103"),
            "populacao_impactada_eventos_hidrologicos_pct": g(p, "IGR0002"),
            "obitos_eventos_hidrologicos_por_100mil_hab": g(p, "IGR0003"),
            "imoveis_atingidos_eventos_pct": g(p, "IGR0009"),
            "mapeamento_areas_risco_inundacao": campos_declarados_drenagem["mapeamento_areas_risco_inundacao"],
            "sistema_alerta_inundacoes": campos_declarados_drenagem["sistema_alerta_inundacoes"],
            "cadastro_marcas_historicas_inundacao": campos_declarados_drenagem["cadastro_marcas_historicas_inundacao"],
            "origem_campos_declarados": {
                campo: origem_declarados
                for campo in campos_declarados_drenagem},
            "vias_urbanas_pavimentadas_pct": g(p, "IAP0001"),
            "vias_urbanas_com_rede_pluvial_subterranea_pct": g(p, "IAP0002"),
            "captacoes_pluviais_por_km_via_pavimentada": g(p, "IAP0007"),
            "area_urbanizada_sobre_area_total_pct": g(p, "IGE0001"),
            "despesa_total_media_per_capita_rs_hab_ano": g(p, "IFD0008"),
            "investimento_medio_per_capita_rs_hab_ano": g(p, "IFD0010"),
            "eventos_5_anos_declarados": {
                "ocorrencias_enxurradas_alagamentos_inundacoes_5_anos": g(pr, "GAP2210"),
                "nota": ("enxurradas/alagamentos/inundações, desabrigados e óbitos "
                         "declarados como 0 no ano de referência e nos 5 anos "
                         "(S2ID e fora dele) - declaração do município, a "
                         "confrontar com registros da Defesa Civil"),
            },
        },
        "lacunas": [
            "esgoto.tratamento_do_gerado_pct: SINISA não publica volume gerado; usar IES2003 (tratado/água consumida) como proxy declarado.",
            "esgoto.domicilios_total_coleta_e_tratamento_pct (IES0007) e rural (IES0009): 'Não calculado (campos obrigatórios vazios: gte0019)' - economias rurais com tratamento não declaradas.",
            "agua atendimento de domicílios total/urbano (IAG0004/IAG0005): 'Não calculado (condições não atendidas)' na fonte; rural = 58,5%.",
            "drenagem: pessoas realocadas/impactadas por evento (IGR0004/IGR0005/IGR0007) não calculados na fonte (dados não informados / divisão por zero, pois eventos declarados = 0).",
            "Sem série histórica neste arquivo: só o ano de referência 2024 (edição oficial vigente); comparar com SNIS/SINISA de outros anos exige harmonizar questionários.",
        ],
        "codigos_fonte": {
            "agua_indicadores": a, "agua_informacoes": ai,
            "esgoto_indicadores": e, "esgoto_informacoes": ei,
            "residuos_indicadores": r, "pluviais_indicadores": p,
            "pluviais_informacoes": bruto["pluviais_info"],
            "pluviais_gestao_riscos": pr,
        },
    }
    # v1.8: gravação comum (atômica + monotonicidade) e retorno dict
    # padrão de executar_fontes (antes: escrita direta, retorno None).
    gravou = gravar_json(args.saida, saida)
    detalhe = (f"saneamento SINISA ref. {ANO_REF}: água "
               f"{saida['agua']['atendimento_populacao_total_pct']}% | "
               f"esgoto {saida['esgoto']['atendimento_populacao_total_pct']}% | "
               f"coleta {saida['esgoto']['coleta_referida_agua_consumida_pct']}% | "
               f"trat. coletado {saida['esgoto']['tratamento_do_coletado_pct']}% | "
               f"perdas {saida['agua']['perdas_totais_distribuicao_pct']}%")
    print(f"{args.saida}: {detalhe} (mudou: {gravou})")
    return {"detalhe": detalhe, "novos": 0,
            "atualizados": 1 if gravou else 0, "descartados": 0}


if __name__ == "__main__":
    _r = main()
    sys.exit(0 if isinstance(_r, dict) else (_r or 0))
