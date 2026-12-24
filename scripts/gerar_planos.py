#!/usr/bin/env python3
"""Gera data/planos.json a partir das extrações em ~/workspace/user/clima/alertas/planos/*.json.
Valores curados das extrações, sempre com documento e página. Rodar após atualizar as extrações."""
import json, os
BASE = os.path.expanduser('~/workspace/user/clima/alertas/planos')
SAIDA = os.path.join(os.path.dirname(__file__), '..', 'data', 'planos.json')

planos = {
 "meta": {"fonte": "Planos municipais de Guaratinguetá (PMMA 2024, PLANCON Tamandaré 2025, PLANCON Estiagem 2026, Plano de Abastecimento SAEG, Plano Diretor de Macrodrenagem R09 dez/2024)",
          "periodo": "documentos de 2024 a 2026", "cobertura": "extração estruturada com página citada",
          "ressalvas": "Geocodificação do Tamandaré é por rua (OpenStreetMap), não shapefile oficial. Régua local do PLANCON (8–10 m) não é comparável à cota SIBH (~572 m) sem conversão.",
          "gerado_em": "2026-12-23"},
 "tamandare": {
  "documento": "PLANCON Jardim Tamandaré (Defesa Civil/COMDEC, 2025)",
  "historico": "Última inundação: fevereiro de 2024, mais de 200 casas atingidas e 60 pessoas resgatadas de bote (p.4).",
  "mecanismo": "Quando o Rio Paraíba do Sul está muito elevado, a Barragem dos Motas perde a capacidade de reter a água do Ribeirão dos Motas de forma controlada e o bairro, baixo e vizinho ao ribeirão, inunda de forma gradual (p.4). Rompimento de barragem não é o cenário deste plano (p.4).",
  "trechos": [
    {"local": "Prainha — Travessa Inglês de Souza", "classe": "Risco muito alto", "residencias": "≈34", "lat": -22.8305, "lon": -45.1966,
     "rotas": ["Rua Inglês de Souza", "Rua Tamandaré"], "pagina": 6, "nota": "Coordenada aproximada no extremo sul da Rua Inglês de Souza (a travessa não está nomeada no OpenStreetMap)."},
    {"local": "Rua Inglês de Souza, do nº 662 ao nº 134", "classe": "Risco alto", "residencias": "29 a 37", "lat": -22.8280, "lon": -45.1968,
     "rotas": ["Rua Inglês de Souza", "Rua Tamandaré", "Rua Prof. Otaviano de Melo", "Rua Paulino José da Silva", "Rua Barão Bocaina", "Rua Joaquim Ferreira Pedro"], "pagina": 7,
     "nota": "Topografia levemente mais alta: elevação pequena gera lâmina baixa ou não inunda; elevação expressiva toma o local rapidamente (p.7)."},
    {"local": "Rua Inglês de Souza, do nº 134 à Escola Zezé Figueiredo e Vila Sapo", "classe": "Risco muito alto", "residencias": "≈60", "lat": -22.8248, "lon": -45.1959,
     "rotas": ["Rua Tamandaré", "Rua Joaquim Ferreira Pedro", "Rua José Antonio Teixeira Machado", "Rua Heitor Vila Lobos"], "pagina": 8,
     "nota": "Leve queda do terreno conduz a água em direção à escola (p.8)."},
    {"local": "Vila Sapo — Rua Prof. Gastão Strang", "classe": "Risco muito alto", "residencias": "≈24", "lat": -22.8246, "lon": -45.1958,
     "rotas": ["Rua Inglês de Souza (única, a mais próxima do ponto de encontro)"], "pagina": 9,
     "nota": "Toda a água converge para uma única drenagem; com o ribeirão alto, a água retorna à vila e chega a 1–2 m na rua (p.9). Fica a 200 m do ponto de encontro (p.10)."}],
  "ponto_encontro": {"local": "Rua Tamandaré, logo abaixo do viaduto da BR-116", "lat": -22.8252, "lon": -45.1956, "pagina": "21-22",
    "nota": "Melhor acesso ao bairro, espaço para viaturas e maquinário, tenda/posto avançado da Defesa Civil com água potável e alimentação (p.21-22)."},
  "abrigo": {"local": "EMEF Profª Luzia de Castro Mittidieri, Rua Santa Clara, Campinho", "lat": -22.8183, "lon": -45.1861, "pagina": 14,
    "nota": "A cerca de 1.800 m do ponto de encontro, 5 minutos de percurso (p.14)."},
  "limiares": [
    {"estado": "Atenção", "criterio": "Barragem entre 8 m e 8,99 m na régua local, ribeirão estável"},
    {"estado": "Alerta", "criterio": "Barragem em 9 m na régua local, ribeirão estável"},
    {"estado": "Alerta Máximo", "criterio": "Barragem acima de 9 m e ribeirão em alta — gatilho de início do plano"},
    {"estado": "Emergência", "criterio": "Barragem entre 9 m e 10 m e ribeirão extravasando"}],
  "limiares_pagina": 12,
  "tempo_resposta": "No pior cenário, uma lâmina de 50 cm leva de 37 a 40 minutos para se instalar (PSB da barragem, p.12).",
  "ressalva_regua": "Os limiares do plano são em metros da régua local da barragem (8 a 10 m). A telemetria que esta ferramenta mostra é a cota altimétrica SIBH, em torno de 572 m. Sem a conversão oficial entre régua e cota, não é possível dizer em qual estado do plano estamos a partir da cota — por isso nenhum estado oficial é afirmado aqui."},
 "estiagem": {
  "documento": "PLANCON Estiagem 2026 (Prefeitura/COMPDEC)",
  "gatilho": [
    {"estado": "Observação", "criterio": "Umidade relativa do ar até 30%"},
    {"estado": "Atenção", "criterio": "Umidade entre 30% e 20%"},
    {"estado": "Alerta", "criterio": "Umidade entre 20% e 12%"},
    {"estado": "Emergência", "criterio": "Umidade abaixo de 12%"}],
  "ocorrencias_2025": {"total": 126, "pagina": 4,
    "por_tipo": [["Fogo em vegetação/mato", 106], ["Fogo em bambuzal", 8], ["Fogo em terreno/lote", 6], ["Incêndios residenciais", 5]],
    "bairros": [["Santa Luzia", 11], ["São Dimas", 8], ["Parque das Garças", 6], ["Centro", 5], ["Jardim Esplanada", 5],
                ["Campo do Galvão", 5], ["Clube dos 500", 5], ["Parque do Sol", 4], ["Tamandaré", 4], ["Vasco da Gama", 4]],
    "tempo_total_combate_h": 220, "tempo_medio": "1h45 por ocorrência"},
  "nota_satelite": "O satélite do INPE contou 27 focos em Guaratinguetá em 2026 nesta ferramenta, contra 126 ocorrências atendidas em 2025 segundo o plano: fogo urbano pequeno, de curta duração, em geral não aparece no satélite. Os dois números medem coisas diferentes e não se substituem."},
 "pmma": {
  "documento": "PMMA — Plano Municipal de Mata Atlântica e Cerrado, aprovado no COMAM em 18/09/2024",
  "sem_meta": "O plano não define meta numérica de cobertura vegetal, hectares a restaurar, nascentes ou corredores, nem prazos e responsáveis por ação; remete o detalhamento a grupo de trabalho futuro no COMAM (p.104). Sem meta e sem linha de base única, não há como medir progresso — este painel mostra os números como estão, sem escolher uma fonte.",
  "cobertura_fontes": [
    {"fonte": "Inventário Florestal SP 2020", "ha": 24809, "pct": ">30% do município", "pagina": 40},
    {"fonte": "MapBiomas 2022 (mata + capoeira + várzea)", "ha": 15313, "pct": "20,86% do município", "pagina": 75},
    {"fonte": "Mapeamento Agroambiental 2018 (mata rural + urbana)", "ha": 23199, "pct": "≈31,3% do município", "pagina": 37}],
  "app": [
    {"tipo": "APP hídrica no perímetro urbano", "ha": 621, "pct_com_mata": 5},
    {"tipo": "APP hídrica na zona rural", "ha": 11855, "pct_com_mata": 42},
    {"tipo": "APP de altitude acima de 1.800 m", "ha": 4315, "pct_com_mata": 62},
    {"tipo": "APP de declividade acima de 100%", "ha": 562, "pct_com_mata": 83}],
  "app_pagina": 62,
  "passivo": "Passivo de APP hídrica a restaurar: de 4.804 a 6.205 hectares conforme o cenário do CAR, com custo estimado de até cerca de R$ 310 milhões no cenário maior. Na área urbana, só 5% da APP hídrica tem mata.",
  "areas_prioritarias": [
    ["Várzea do Rio Paraíba do Sul + parques e vazios urbanos", "Extremamente alta", 676],
    ["APPs da bacia do Rio Piagui fora da APASM", "Extremamente alta", 317],
    ["APPs da bacia do Ribeirão Guaratinguetá fora da APASM", "Muito alta", 407],
    ["Parque Municipal Serra da Mantiqueira", "Muito alta", 178],
    ["Serra do Quebra-Cangalha (a partir da cota 639 m)", "Muito alta", 19550],
    ["APASM — Área de Proteção Ambiental Serra da Mantiqueira", "Alta", 26807],
    ["Pedra Grande (Gomeral)", "Alta", 417],
    ["APP do Ribeirão São Gonçalo", "Alta", 81]],
  "areas_pagina": 101,
  "links": [
    ["DataGEO SP — camadas ambientais estaduais", "https://datageo.ambiente.sp.gov.br/app/?ctx=DATAGEO"],
    ["ACEVP — corredor ecológico Vale do Paraíba", "https://corredorecologico.com.br/"],
    ["Plataforma PMMA (monitoramento citado no plano)", "https://www.pmma.etc.br/"]]},
 "abastecimento": {
  "documento": "Plano de Abastecimento de Água (SAEG, dados 2021–2023, horizonte 2024–2043), aprovado pelo Decreto 10.309/2024",
  "captacoes": [
    {"manancial": "Ribeirão Guaratinguetá (principal)", "outorga_m3h": 1600, "uso_medio_2023_m3h": 1297, "pagina": 29,
     "nota": "Boa qualidade no período seco; cor e turbidez altas no chuvoso."},
    {"manancial": "Ribeirão dos Lemes", "outorga_m3h": 130, "uso_medio_2023_m3h": 121, "pagina": 29,
     "nota": "Água de ótima qualidade da Serra da Mantiqueira, chega por gravidade."},
    {"manancial": "Rio Piagui — Pilões", "outorga_m3h": 1.2, "uso_medio_2023_m3h": None, "pagina": 43, "nota": "Sistema isolado pequeno."},
    {"manancial": "Córrego Sertãozinho — Rocinha", "outorga_m3h": 18, "uso_medio_2023_m3h": None, "pagina": 43, "nota": "Em reserva: o bairro é atendido por poço."}],
  "pocos": "12 poços tubulares completam o sistema (6 urbanos e 6 isolados).",
  "reservacao_m3": 16970,
  "cobertura_pct": 99.68,
  "perdas": {"atual_pct": 48.46, "divergencia": "O plano traz 48,46% de perdas na página 26 e 46,46% na tabela de metas da página 105 — divergência interna declarada, sem escolher um dos dois.",
             "metas": [["2027", 40], ["2031", 35], ["2043", 30]]},
  "investimento": "R$ 184,6 milhões previstos no horizonte do plano.",
  "nota_estiagem": "A contingência de estiagem do plano não traz gatilhos quantitativos nem plano específico das captações; nova captação só aparece estudada em 2030. É por isso que cruzar chuva acumulada e cota dos Mottas aqui é leitura desta ferramenta, não regra do plano."},
}

macro_path = os.path.join(BASE, 'macrodrenagem.json')
if os.path.exists(macro_path):
    import sqlite3
    db = sqlite3.connect(os.path.expanduser('~/workspace/user/clima/alertas/alertas.db'))
    db.row_factory = sqlite3.Row
    bacias = [{'nome': r['nome'], 'area_km2': r['area_km2'], 'curso_principal': r['nome'],
               'observacao': f"{r['populacao_setores']:,} moradores nos setores da bacia; só {r['area_permeavel_pct']}% de área permeável; vazão de projeto TR100/30 min {r['qp_tr100_30min_m3s']} m³/s".replace(',', '.'),
               'pagina': 117} for r in db.execute('SELECT * FROM planos_bacias_drenagem ORDER BY area_km2 DESC')]
    pontos = [{'local': f"{r['local']} ({r['bairro']})" if r['bairro'] else r['local'], 'bacia': r['bacia'],
               'problema': (r['causa_descricao'] or '') + (f" Prejuízo estimado no TR100: R$ {r['prejuizo_tr100_rs']:,.0f}.".replace(',', '.') if r['prejuizo_tr100_rs'] else ''),
               'pagina': r['pagina']} for r in db.execute('SELECT * FROM planos_pontos_criticos ORDER BY prejuizo_tr100_rs DESC')]
    obras = [{'nome': r['descricao'][:180], 'local': r['bacia_local'], 'custo_reais': r['custo_rs'],
              'prazo': r['prazo_horizonte'], 'pagina': r['pagina']}
             for r in db.execute('SELECT * FROM planos_obras_drenagem')]
    planos['macrodrenagem'] = {
      'documento': 'Plano Diretor de Macrodrenagem, Relatório Técnico R09 (TCA Soluções/FEHIDRO, dez/2024, 505 págs.)',
      'resumo': 'O plano estuda 12 bacias que somam 376 km², cerca de metade do município, e propõe obras de drenagem para os pontos onde a água trava. '
                'Ele não estuda o Rio Paraíba do Sul, o Ribeirão Guaratinguetá, o Lemes nem o Piagui como bacias. '
                'Os anexos de desenhos, pontos detalhados e quantitativos vieram só com folha de título, sem conteúdo, e as manchas de inundação não estão no texto.',
      'criterios': 'Chuvas de projeto para tempos de retorno de 5 a 100 anos e durações de 30 a 120 minutos; verificação e prejuízos no TR100 de 30 minutos; '
                   'redes de microdrenagem no TR25. A chuva de referência vem da estação Bonfim, em Campos do Jordão, e o cenário é só o atual, sem futuro climático. '
                   'Para comparar: a chuva de 24 horas do TR100 no plano é 133,9 mm, e 2026 já somou 1.869 mm até 22/12 nesta ferramenta, acima da média de projeto de 1.521 mm ao ano.',
      'bacias': bacias, 'pontos_criticos': pontos, 'obras': obras,
      'total_obras': 'R$ 25.279.751,65 (p.220): R$ 14,67 milhões de macrodrenagem e R$ 10,61 milhões de microdrenagem. '
                     'Sem prioridade por obra; prazos só por fase, de imediato até 20 anos (p.175). '
                     'O prejuízo somado dos pontos no TR100 é de cerca de R$ 2,93 milhões, e o plano alega retorno em 8 eventos extremos.',
      'tamandare': 'O plano confirma os pontos da Rua Inglês de Souza e propõe alargar o canal do Ribeirão dos Motas para 24 m em cerca de 1,5 km, '
                   'com reservatório de retenção de 52.073 m³. Mas não cita a Vila Sapo nem a Prainha, não traz o número de casas, os limiares da barragem, '
                   'rotas, abrigo nem a inundação de fevereiro de 2024 — para emergência, quem manda é o PLANCON.',
      'comparacao': 'Contra a carta IPT/CPRM de 2015, o plano reproduz a suscetibilidade sem quantificar área ou população por classe. '
                    'Contra a chuva medida, a premissa pluviométrica está defasada: 2026 é o ano mais chuvoso da série ANA e dezembro teve 375 mm em 30 dias, '
                    'sem que o plano tenha cenário de chuva futura.'}

with open(SAIDA, 'w', encoding='utf-8') as f:
    json.dump(planos, f, ensure_ascii=False, indent=1)
print('ok', SAIDA, os.path.getsize(SAIDA), 'bytes; macrodrenagem:', 'macrodrenagem' in planos)
