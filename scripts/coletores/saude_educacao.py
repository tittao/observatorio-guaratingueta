"""Fontes sociais oficiais para a próxima versão. Sem coleta pesada no site.

Saúde: DATASUS, TabNet, OpenDataSUS, CNES, SIM, SINASC, SINAN, SIH, SIA e SI-PNI.
Educação: INEP, Censo Escolar, IDEB, SAEB, MEC e FNDE.
Filtro municipal: código IBGE 3518404. Publicar apenas agregado seguro.
Arquivo bruto, hash, data de extração e dicionário ficam fora do site.
"""
CODIGO_IBGE = "3518404"
FONTES = {
    "datasus": "https://datasus.saude.gov.br/",
    "opendatasus_covid_vacinacao": "https://opendatasus.saude.gov.br/dataset/covid-19-vacinacao",
    "cnes_estabelecimentos_2026": "https://dadosabertos.saude.gov.br/dataset/cnes_estabelecimentos_cadastrados/resource/88d5cffc-ad46-47c7-bec5-859504babad0",
    "inep_censo_escolar_2026_fundeb": "https://www.gov.br/inep/pt-br/centrais-de-conteudo/noticias/censo-escolar/mec-publica-resultados-finais-do-censo-escolar-2026-para-repasses-do-fundeb-e-inep-disponibiliza-os-dados-em-formato-de-painel",
}
PENDENCIAS = [
    "Extrair matrícula municipal da Portaria MEC 875 e do painel INEP.",
    "Baixar microdado do Censo Escolar filtrado por Guaratinguetá.",
    "Conferir IDEB 2025 municipal e por escola na planilha oficial.",
    "Coletar CNES completo e validar coordenadas antes de regionalizar.",
    "Reconciliar COVID entre boletim municipal, SINAN, SIVEP-Gripe e SIM.",
]
if __name__ == "__main__":
    print(CODIGO_IBGE, FONTES, PENDENCIAS, sep="\n")
