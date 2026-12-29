"""Fontes novas da v1.15 Beta: registro de integração e fila de coleta.

Este módulo não coleta nada sozinho. Ele documenta, em código, o estado
de cada fonte incorporada em data/fontes-novas.json: o que já virou
referência citada, o que depende de credencial ou de cadastro pessoal
do autor e o que segue como lacuna declarada. Coleta automática só
entra quando houver rota pública documentada, filtro municipal pelo
código IBGE 3518404 quando aplicável, hash do arquivo bruto e data de
captura, no padrão dos demais coletores.
"""
CODIGO_IBGE = "3518404"
ROTAS = {
    "hub_sp_aguas_paraiba": "https://hub.spaguas.sp.gov.br/painel-seguranca-hidrica/paraiba-do-sul",
    "ana_sar_paraiba": "https://www.gov.br/ana/pt-br/sala-de-situacao/paraiba-do-sul",
    "siga_ceivap": "https://www.sigaceivap.org.br/saibaMais",
    "snisb": "https://www.snirh.gov.br/portal/snisb",
    "aneel_siga": "https://dadosabertos.aneel.gov.br/dataset/siga-sistema-de-informacoes-de-geracao-da-aneel",
    "sgb_suscetibilidade": "https://geoservicos.sgb.gov.br/ogcapi/",
    "adaptabrasil": "https://adaptabrasil.mcti.gov.br/",
    "sisagua": "https://www.gov.br/saude/pt-br/composicao/svsa/saude-ambiental/vigiagua/sisagua",
    "cemaden_mapa": "https://mapainterativo.cemaden.gov.br/",
    "hidroweb_api": "https://www.snirh.gov.br/hidroweb/acesso-api",
    "ons_abertos": "https://dados.ons.org.br/",
    "s2id": "https://dados.gov.br/dados/conjuntos-dados/s2id_sedec",
    "infoaguas": "https://sistemainfoaguas.cetesb.sp.gov.br",
    "simqua": "https://simqua.cetesb.sp.gov.br",
}
FILA = [
    "Parâmetros brutos por campanha dos pontos GUAT 02800, PARB 02530, PARB 02600 e PARB 02700 pelo XLSX de dados abertos da CETESB, com hash e captura datada.",
    "Coordenadas do ponto PARB 02530 pelo XLSX ou KMZ de caracterização dos pontos da CETESB.",
    "Coletor SIMQUA das estações EF24 Pindamonhangaba e EF26 Queluz, médias diárias, após mapeamento técnico dos endpoints públicos, leitura de trecho rotulada.",
    "Série horária QUALAR da estação Guaratinguetá com cadastro do autor; o boletim diário segue como coletor vigente.",
    "Migração dos coletores ANA para a nova API do HidroWeb quando a credencial do autor existir.",
    "Individualizar estações hidrológicas, geotécnicas e de umidade do solo do CEMADEN dentro do município antes de qualquer uso.",
    "Conferir o código ANA de Queluz no inventário do HidroWeb, 58235100 ou 58235000, antes de automatizar o ponto de controle PC-06.",
    "Coleta municipal do Sisagua em CSV, separando controle do prestador e vigilância, sem somar as duas séries.",
]
if __name__ == "__main__":
    print(CODIGO_IBGE, ROTAS, FILA, sep="\n")
