# -*- coding: utf-8 -*-
"""Gera data/censo-setores.json e data/geografia/setores-2022.geojson no repo
a partir do processamento do Censo 2022 por setor (pasta censo2022-setores)."""
import json
PROC = '/home/hatch/workspace/censo2022-setores/processado/'
REPO = '/home/hatch/workspace/observatorio-guaratingueta/'
A = json.load(open(PROC + 'setores_atributos.json'))
E = json.load(open(PROC + 'setores_espacial.json'))
B = json.load(open(PROC + 'bairros_agregado.json'))
T = json.load(open(PROC + 'teste_resultado.json'))
malha = json.load(open(PROC + 'setores_malha.geojson'))

bairros = []
for nome, d in B.items():
    if d['pop'] < 300: continue
    bairros.append(dict(bairro=nome, pessoas=round(d['pop']),
        pct_negros=round(100*d['neg']/d['pop'],1), pct_branca=round(100*d['bra']/d['pop'],1),
        negros_expostos_inundacao=round(d['exp'])))
bairros.sort(key=lambda x: -x['pessoas'])

saida = {
 "meta": {"fonte": "IBGE, Censo Demográfico 2022, Agregados por Setores Censitários (arquivos Básico, Cor ou raça, Demografia, Características do domicílio 2, Alfabetização e Rendimento do responsável, versões de 2025 e 2026) e malha de setores com atributos; Instituto Geológico de São Paulo, polígonos de risco de inundação e escorregamento; Copernicus DSM para altitude; FBDS para distância ao rio",
   "periodo": "Censo 2022 (data de referência 31/07/2022); risco IG mapeado em 2012; processamento próprio em 29/12/2026",
   "municipio": "Guaratinguetá", "codigo_ibge": 3518404},
 "leitura": "A base que faltava entrou: cor ou raça, renda do responsável, água, esgoto e alfabetização setor a setor, cruzados com risco, altitude e distância ao rio. O teste de racismo ambiental desenhado na v1.15 foi executado com código aberto e o veredito continua inconclusivo, agora por motivo medido: há desproporção bruta de exposição e desigualdade racial confirmada em esgoto e alfabetização, mas o efeito racial independente não se sustenta no modelo ajustado por renda, altitude e distância ao rio, e a mancha dos Mottas aponta na direção contrária.",
 "numeros": [
   {"rotulo": "Setores censitários definitivos", "valor": "251 setores",
    "nota": "245 com atributos temáticos completos e 241 na análise espacial. A malha preliminar usada até a v1.15 tinha 236 setores e foi substituída pela definitiva."},
   {"rotulo": "População negra por setor, critério IBGE", "valor": "41.192 pessoas, 34,9 por cento",
    "nota": "Soma de pretos e pardos setor a setor. O total municipal do SIDRA é 41.211: a diferença de 19 pessoas vem do sigilo do IBGE em células pequenas, que substitui valores por X nos arquivos por setor."},
   {"rotulo": "Exposição a risco de inundação do IG", "valor": "negros 3,27 por cento, brancos 2,46 por cento",
    "nota": "População exposta estimada por interpolação areal: 1.345 pessoas negras e 1.874 brancas. Razão de risco 1,33, com intervalo de confiança de 95 por cento de 1,24 a 1,43 e qui-quadrado 65,7."},
   {"rotulo": "Esgoto em rede por raça do responsável", "valor": "negros 86,88 por cento, brancos 90,12 por cento",
    "nota": "Domicílios particulares permanentes ocupados com destinação do esgoto para rede geral ou pluvial, por cor ou raça da pessoa responsável: 41.822 domicílios. Diferença de 3,24 pontos percentuais, qui-quadrado 102,4."},
   {"rotulo": "Analfabetismo de 15 anos ou mais", "valor": "negros 2,75 por cento, brancos 1,58 por cento",
    "nota": "Pessoas que não sabem ler e escrever, Censo 2022 por setor somado ao município. Qui-quadrado 153,5. A taxa negra é 1,74 vez a branca."},
   {"rotulo": "Veredito do teste de racismo ambiental", "valor": "Inconclusivo, com desproporção bruta medida",
    "nota": "O modelo ajustado por renda mediana, altitude e distância ao rio não sustenta efeito racial independente (razão de chances 1,24 por 10 pontos percentuais de população negra, p igual a 0,58), e a mancha dos Mottas expõe mais brancos. Critério completo nem confirmado nem refutado."}],
 "teste": T,
 "saneamento_raca": json.load(open(PROC + 'agregados_raciais.json')),
 "bairros": bairros,
 "metodo": [
   "População exposta estimada por interpolação areal: pessoas do setor multiplicadas pela fração da área do setor dentro do polígono de risco. É leitura ecológica de setor, não endereço de morador.",
   "Setores com menos de 50 moradores saem dos modelos. Setor pequeno demais não sustenta taxa e pode expor dado frágil.",
   "Modelo principal: regressão logística com o setor como unidade, exposição igual a fração de área em risco de inundação de 10 por cento ou mais, controles de renda mediana do responsável (log), altitude do centroide no Copernicus DSM e distância do centroide ao curso de água FBDS mais próximo.",
   "Autocorrelação espacial medida pelo I de Moran da participação negra: 0,514, com p igual a 0,001 em 999 permutações. Setores vizinhos se parecem, e isso reduz a independência das observações.",
   "Sensibilidade por limiar de exposição (1, 10, 25 e 50 por cento), por recorte urbano e pela mancha dos Mottas C1 como exposição alternativa. Correção de Bonferroni aplicada à família de três exposições brutas.",
   "Bairro nesta base é o NM_BAIRRO do IBGE por setor, delimitação do instituto, que pode não coincidir com o limite usado pela Prefeitura ou pela percepção local."],
 "lacunas": [
   "IPVS 2022 por setor censitário (SEADE) segue sem download nesta máquina: a fonte registra bloqueio de conexão a partir desta VM em 24/12/2026. O IPVS entra agregado ao município, e a renda mediana do Censo faz o controle socioeconômico por setor.",
   "Atlas de Desastres não traz setor censitário nos registros de Guaratinguetá (campo vazio nos 13 registros): desastre por setor não é calculável com essa base.",
   "Equipamentos de saúde e de educação não têm coordenadas oficiais validadas na base atual: distância por setor a UBS e escola segue fora do teste até a geocodificação ser conferida.",
   "Células pequenas do Censo por setor vêm omitidas por sigilo (X): somas por setor diferem dos totais municipais do SIDRA em até 173 pessoas nas categorias de cor ou raça."]}
json.dump(saida, open(REPO + 'data/censo-setores.json', 'w'), ensure_ascii=False, indent=1)

attrs = {}
for cod, s in A.items():
    e = E.get(cod, {})
    attrs[cod] = {"setor": cod, "bairro_ibge": s.get('bairro_ibge'), "situacao": s.get('situacao'),
        "pessoas": s.get('pessoas'), "pct_negros": s.get('pct_negros'), "pct_branca": s.get('pct_branca'),
        "renda_mediana_resp": s.get('renda_mediana_resp'),
        "frac_inundacao_ig": e.get('frac_inundacao_ig'), "frac_escorregamento_ig": e.get('frac_escorregamento_ig'),
        "frac_mancha_mottas_c1": e.get('frac_mancha_mottas_c1'), "dist_rio_m": e.get('dist_rio_m'),
        "altitude_m": e.get('altitude_m')}
for f in malha['features']:
    f['properties'] = attrs.get(f['properties']['setor'], f['properties'])
json.dump(malha, open(REPO + 'data/geografia/setores-2022.geojson', 'w'), ensure_ascii=False)
print("censo-setores.json e setores-2022.geojson gravados; bairros:", len(bairros))
