# Proveniência dos JSON temáticos

Gerado por `scripts/proveniencia_tematicos.py` (extrator v1.0 (v1.9 Beta)) a partir dos JSON atuais. Não editar à mão: rode o script. `--validar` confere sem escrever.

Regra: cada campo/bloco lista a fonte documento+página **quando ela consta no próprio JSON** (campo `fonte`/`fontes` do bloco, citação como último elemento do item, ou citação dentro do texto do campo). Sem essa marca, a linha declara a lacuna — a `meta.fonte` do arquivo inteiro não é atribuída a campo nenhum, para não inventar precisão.

## Barragem dos Mottas — `data/mottas.json`

- SHA-256 do JSON: `a25725d08a167580e99d42620edc8aed3ac0977be2c4983972233d7a08505449`
- meta.fonte (arquivo inteiro): Plano de Segurança da Barragem (PSB) dos Mottas, 4 volumes, nov–dez/2022 (COBE Engenharia e Geotecnia para a Prefeitura de Aparecida; fiscalização DAEE, Portaria DAEE nº 3.318/2022)
- meta.cobertura: extração com documento e página; telefones pessoais e CPF não extraídos
- meta.periodo: documentos de 2022; barragem em operação desde 1966
- meta.gerado_em: 2026-12-28
- meta.ressalvas: Os volumes trazem a marca 'somente para uso oficial, não para distribuição': aqui entra síntese factual com citação, nunca o documento. Cotas do PSB (crista 577,10 m) divergem do extravasamento informado pela API SIBH (582,14 m) — datum não declarado em nenhum dos dois; a divergência é declarada na página, sem conversão inventada.
- Campos/blocos listados: 83 (45 com documento+página/artigo, 2 com documento sem página, 36 em lacuna declarada)

Lacunas já declaradas no JSON:
- `lacunas`: Conversão régua local (PLANCON 8–10 m) × cota altimétrica: não existe nos documentos; régua estava danificada em 2022.
- `lacunas`: Datum das cotas do PSB × datum da API SIBH: divergência de 5,04 m no topo, sem explicação localizada.
- `lacunas`: Cumprimento do Plano de Ação e Melhorias e do PAE depois de 2022 (reparos, sirenes, rotas, simulados): sem evidência nos documentos.
- `lacunas`: Custos de desassoreamento e de aumento da capacidade de vertimento: nenhum valor nos 4 volumes.
- `lacunas`: População na mancha de ruptura: só contagem de edificações, sem pessoas.
- `lacunas`: Tipo e dimensões das comportas, parâmetros da IDF e quantificação do assoreamento: não apresentados.

| Campo/bloco | Valor (resumo) | Fonte no JSON | Origem da citação | Página/artigo | Status |
|---|---|---|---|---|---|
| `bacia.area_km2` | 77.5 | RT-003, p.20, 32; RT-004, p.19 | campo fonte do bloco `bacia` | p.20, 32; p.19 | documento + página/artigo no JSON |
| `bacia.fonte` | RT-003, p.20, 32; RT-004, p.19 | RT-003, p.20, 32; RT-004, p.19 | campo fonte do próprio bloco | p.20, 32; p.19 | documento + página/artigo no JSON |
| `bacia.nota` | Área de drenagem do PSB (77,5 km²) difere da do estudo UNESP de 2007 (102,4 km²): métodos e recortes diferentes, ambos declarados. | PSB | citação dentro do próprio campo | não consta | documento no JSON; página não consta (lacuna de página) |
| `bacia.precipitacao_media_mm` | 1350 | RT-003, p.20, 32; RT-004, p.19 | campo fonte do bloco `bacia` | p.20, 32; p.19 | documento + página/artigo no JSON |
| `bacia.talvegue_km` | 15.859 | RT-003, p.20, 32; RT-004, p.19 | campo fonte do bloco `bacia` | p.20, 32; p.19 | documento + página/artigo no JSON |
| `bacia.tempo_concentracao_h` | 2.58 | RT-003, p.20, 32; RT-004, p.19 | campo fonte do bloco `bacia` | p.20, 32; p.19 | documento + página/artigo no JSON |
| `bacia.vazao_media_m3s` | 0.95 | RT-003, p.20, 32; RT-004, p.19 | campo fonte do bloco `bacia` | p.20, 32; p.19 | documento + página/artigo no JSON |
| `cotas[0]` | Base do barramento; 555.0; null | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `cotas[1]` | Nível mínimo operacional (reservatório vazio); 565.0; 0.0 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `cotas[2]` | Soleira do vertedouro = nível máximo normal; 573.9; 0.563 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `cotas[3]` | Nível máximo maximorum (cheia de projeto); 576.1; 1.169 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `cotas[4]` | Crista da barragem; 577.1; 1.517 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_cota_volume[0]` | 565; 0.0 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_cota_volume[1]` | 567; 0.008 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_cota_volume[2]` | 569; 0.065 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_cota_volume[3]` | 571; 0.194 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_cota_volume[4]` | 573; 0.424 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_cota_volume[5]` | 573.9; 0.563 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_cota_volume[6]` | 575; 0.767 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_cota_volume[7]` | 576.1; 1.169 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_cota_volume[8]` | 577.1; 1.517 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `curva_fonte` | Batimetria ago/2022 + IGC 1:10.000 (RT-003, p.23–25). Volumes de projeto originais eram muito maiores (6 hm³) — perda atribuível a assoreamento, não q… | RT-003, p; PSB | citação dentro do próprio campo | p.23–25 | documento + página/artigo no JSON |
| `divergencia_datum` | A API SIBH informa extravasamento em 582,14 m e cota atual em torno de 572 m. O PSB põe a soleira do vertedouro em 573,90 m e a crista em 577,10 m. Sã… | API SIBH; PSB | citação dentro do próprio campo | não consta | documento no JSON; página não consta (lacuna de página) |
| `estrutura[0]` | Tipo; Concreto gravidade maciço, 6 blocos com juntas de contração … | RT-003, p.8 | último elemento do item (citação no JSON) | p.8 | documento + página/artigo no JSON |
| `estrutura[1]` | Altura; 22,10 m (crista 577,10 − base 555,00); ficha técnica diz 27,… | RT-003, p.8, 32 | último elemento do item (citação no JSON) | p.8, 32 | documento + página/artigo no JSON |
| `estrutura[2]` | Crista; 82,00 m de comprimento × 2,00 m de largura, na cota 577,10 m | RT-003, p.8, 32 | último elemento do item (citação no JSON) | p.8, 32 | documento + página/artigo no JSON |
| `estrutura[3]` | Vertedouro; Superfície, perfil Creager, soleira livre na cota 573,90 m, … | RT-003, p.8, 25, 32–33 | último elemento do item (citação no JSON) | p.8, 25, 32–33 | documento + página/artigo no JSON |
| `estrutura[4]` | Descarregadores de fundo; 2 galerias tipo bueiro celular junto às margens, seção 1,50 … | RT-003, p.8, 25, 33 | último elemento do item (citação no JSON) | p.8, 25, 33 | documento + página/artigo no JSON |
| `estrutura[5]` | Comportas; Uma por galeria, acionamento manual por volante, sem indicad… | RT-003, p.33; RT-006, p.17 | último elemento do item (citação no JSON) | p.33; p.17 | documento + página/artigo no JSON |
| `estrutura[6]` | Fundação; Rocha granítico-gnáissica (Complexo Embu), rasa; sem plantas… | RT-003, p.12–14, 32 | último elemento do item (citação no JSON) | p.12–14, 32 | documento + página/artigo no JSON |
| `estrutura[7]` | Drenagem interna; Galeria de inspeção com 9 drenos verticais de fundação e 2 d… | RT-003, p.8, 29–31 | último elemento do item (citação no JSON) | p.8, 29–31 | documento + página/artigo no JSON |
| `fontes_continuas[0]` | SP Águas/SIBH — API pública de medições (estação 2D-067); Cota diária da barragem desde mai/2025; já coletada diariame…; em uso | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `fontes_continuas[1]` | ANA/SNISB — Sistema Nacional de Informações sobre Segurança …; Cadastro nacional da barragem (classe, CRI/DPA) para conferi…; verificado em 28/12/2026… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `fontes_continuas[2]` | Documentos do PSB (2022); Nenhuma URL de fonte de dados nos 4 volumes; monitoramento p…; sem extração contínua | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `fontes_continuas[3]` | Prefeitura de Aparecida / SP Águas; Rota para confirmar cumprimento do PAM/PAE, datum das cotas …; a solicitar | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.amortecimento` | Com reservatório vazio e comportas abertas, atenua o pico em 26% (TR 50) e 22% (TR 100). Para TR 500, 1.000 e 10.000 não há atenuação: a barragem seri… | RT-003, p; RT-004, p | citação dentro do próprio campo | p.23; p.23 | documento + página/artigo no JSON |
| `hidrologia.capacidade.galerias_m3s` | 75.4 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.capacidade.nota` | Capacidade com nível na crista (577,10 m). Ficha técnica chama 363,9 m³/s de vazão de projeto do extravasor, TR 280 anos (RT-003, p.26, 32). | RT-003, p | citação dentro do próprio campo | p.26, 32 | documento + página/artigo no JSON |
| `hidrologia.capacidade.total_m3s` | 363.9 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.capacidade.vertedouro_m3s` | 288.5 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.metodo` | Hidrogramas SCS (CN=65), chuvas intensas por IDF de SP, duração 6 h (RT-003, p.19–22). Parâmetros da IDF não apresentados. | RT-003, p | citação dentro do próprio campo | p.19–22 | documento + página/artigo no JSON |
| `hidrologia.regra_operacional` | Comportas das galerias totalmente abertas o tempo todo, reservatório no menor nível possível (cerca de 565,00 m) (RT-004, p.5). | RT-004, p | citação dentro do próprio campo | p.5 | documento + página/artigo no JSON |
| `hidrologia.tr_vazao[0]` | 2; 75 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.tr_vazao[1]` | 5; 107 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.tr_vazao[2]` | 10; 134 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.tr_vazao[3]` | 50; 224 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.tr_vazao[4]` | 100; 276 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.tr_vazao[5]` | 500; 422 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.tr_vazao[6]` | 1000; 499 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.tr_vazao[7]` | 10000; 851 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `hidrologia.veredito` | Capacidade máxima (363,9 m³/s) inferior à cheia decamilenar (851 m³/s): não atende à Instrução Técnica DAEE nº 11/2017. Recomendações do PSB: desassor… | RT-004, p; Instrução Técnica DAEE nº 11/2017; PSB | citação dentro do próprio campo | p.17–18, 25–26 | documento + página/artigo no JSON |
| `historico[0]` | Até os anos 1960; Enchentes esporádicas do ribeirão dos Mottas alagavam a área… | RT-003, p.6 | último elemento do item (citação no JSON) | p.6 | documento + página/artigo no JSON |
| `historico[1]` | 1966; DAEE constrói e põe em operação a barragem (projeto Geotécni… | RT-003, p.6 | último elemento do item (citação no JSON) | p.6 | documento + página/artigo no JSON |
| `historico[2]` | 1967–1999; Estudo da UNESP estima perda de cerca de 16% do volume útil …; Simões et al. 2007 (estudo) | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `historico[3]` | 1999; Placa de reforma na margem direita, sem documentos técnicos … | RT-003, p.6 | último elemento do item (citação no JSON) | p.6 | documento + página/artigo no JSON |
| `historico[4]` | 2018; DAEE cede o empreendimento e a responsabilidade legal à Pref… | RT-003, p.5–6 | último elemento do item (citação no JSON) | p.5–6 | documento + página/artigo no JSON |
| `historico[5]` | 2022; Elaboração do PSB (4 volumes) e primeira Inspeção de Seguran… | RT-003, p.5; RT-006, p.4, 14 | último elemento do item (citação no JSON) | p.5; p.4, 14 | documento + página/artigo no JSON |
| `historico[6]` | fev/2024; Última inundação do Jardim Tamandaré: mais de 200 casas atin… | PLANCON Tamandaré 2025, p.4 | último elemento do item (citação no JSON) | p.4 | documento + página/artigo no JSON |
| `historico[7]` | mai/2025; Começa a telemetria pública SIBH 2D-067 nesta ferramenta (an…; SP Águas/SIBH | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `identificacao.classe` | B | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.coordenadas` | 22°53'15,43"S, 45°13'08,15"W (SIRGAS 2000) | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.cri` | Médio (48 pontos) | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.dpa` | Alto (18 pontos) | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.finalidade` | Controle e amortecimento de cheias — finalidade única. Em época normal o reservatório fica vazio, com os descarregadores de fundo abertos liberando to… | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.fiscalizador` | DAEE (hoje SP Águas), barragens não hidrelétricas em rios de domínio estadual | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.fonte` | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do próprio bloco | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.municipio` | Aparecida/SP (protege Guaratinguetá, cerca de 8 km a jusante) | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.nome` | Barragem dos Mottas | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.proprietario` | Prefeitura Municipal de Aparecida (desde 2018; antes, DAEE) | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `identificacao.rio` | Ribeirão dos Mottas, afluente da margem direita do rio Paraíba do Sul | PSB Vol. I (RT-003), p.5–7, 32, 35–43; Vol. IV (RT-006), p.11–14 | campo fonte do bloco `identificacao` | p.5–7, 32, 35–43; p.11–14 | documento + página/artigo no JSON |
| `lacunas` | Conversão régua local (PLANCON 8–10 m) × cota altimétrica: n…; Datum das cotas do PSB × datum da API SIBH: divergência de 5…; Cumprimento do Plano de … | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `ruptura.cenarios[0]` | C0 — cheia decamilenar sem ruptura; 2903; 1932; Mancha da própria cheia extrema, sem rompimento | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `ruptura.cenarios[1]` | C1 — ruptura em dia seco; 2085; 1173; Pico menor que a cheia decamilenar, mas tempos mais críticos… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `ruptura.cenarios[2]` | C2/C3 — ruptura com cheia decamilenar; 2903; 1932; Cenários mais danosos em risco hidrodinâmico | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `ruptura.emergencia` | Níveis N0 (azul, normal) a N4 (vermelho, ruptura iminente); notificação às Defesas Civis de Aparecida, Guaratinguetá e Potim (RT-005, p.12–13, 21–25). | RT-005, p | citação dentro do próprio campo | p.12–13, 21–25 | documento + página/artigo no JSON |
| `ruptura.modelo` | HEC-RAS, 11 seções até 10,9 km a jusante; ZAS (zona de autossalvamento) de 10 km (RT-005, p.14–17). | RT-005, p | citação dentro do próprio campo | p.14–17 | documento + página/artigo no JSON |
| `ruptura.nota` | Contagem é de edificações na mancha (2.903 no total; 1.932 em Guaratinguetá, 963 em Aparecida, 8 em Potim; 8 pontes), sem contagem de população. Cenár… | RT-005, p | citação dentro do próprio campo | p.15–18; p.4 | documento + página/artigo no JSON |
| `seguranca.custos` | Nenhum valor monetário nos 4 volumes. | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `seguranca.estabilidade` | Análise de corpo rígido do bloco mais alto em 9 cenários (inclui sismo pseudo-estático e drenos inoperantes): atende aos critérios em todos, 'situação… | RT-004, p | citação dentro do próprio campo | p.42–50 | documento + página/artigo no JSON |
| `seguranca.inspecao_2022` | Nível de perigo 'Atenção': anomalias não comprometem de imediato, mas podem progredir. Sem indícios aparentes de instabilidade; falta documentação, co… | RT-006, p | citação dentro do próprio campo | p.14 | documento + página/artigo no JSON |
| `seguranca.instrumentacao` | Em 2022 não havia piezômetros, medidores de vazão nem marcos topográficos. Plano: régua linimétrica com leitura diária, 7 marcos topográficos, medidor… | RT-004, p | citação dentro do próprio campo | p.11–15 | documento + página/artigo no JSON |
| `seguranca.patologias` | Fissuras e deterioração do concreto, juntas danificadas, drenos de fundação obstruídos com percolação, corrosão das comportas e acionamentos, vegetaçã… | RT-006, p | citação dentro do próprio campo | p.15–18 | documento + página/artigo no JSON |
| `seguranca.prazos` | Reparos do Plano de Ação e Melhorias concentrados em jan–jun/2023; inspeções semestrais planejadas 2023–2028; sirenes, rotas de fuga e sinalização pre… | RT-005, p; RT-006, p | citação dentro do próprio campo | p.26–28; p.15–18 | documento + página/artigo no JSON |

## Barragem Piagui e o arroz — `data/piagui.json`

- SHA-256 do JSON: `03e89bc5bd8b76c8d66f0032ee06c327231d3f4ae041278254ff08d0c6681b5e`
- meta.fonte (arquivo inteiro): IBGE/SIDRA PAM tabela 1612; CATI/CDRS e APTA (Secretaria de Agricultura SP); Prefeitura de Guaratinguetá; DAEE/SP Águas; SNISB/ANA; Paes Junior & Simões, Ambi-Agua 2006
- meta.cobertura: Barragem Piagui, Colônia do Piagui e produção municipal de arroz
- meta.periodo: PAM 2010–2025; pôlder 1960–2021; outorga 2018
- meta.gerado_em: 2026-12-28
- meta.ressalvas: Áreas de recortes diferentes: 2.200 ha é o pôlder (tabela DAEE 2000), 1.300 ha é a área cultivada/outorgada (2018–2021) e 2.100 ha é a área colhida municipal da PAM. Área colhida repetida em 2.100 ha desde 2019 sugere estimativa, não medição anual fina.
- Campos/blocos listados: 60 (0 com documento+página/artigo, 30 com documento sem página, 30 em lacuna declarada)

Lacunas já declaradas no JSON:
- `barragem.lacunas`: Altura, volume, cota, categoria de risco (CRI) e dano potencial (DPA) não localizados em fonte aberta — risco não pode ser afirmado nem negado.
- `barragem.lacunas`: Plano de segurança, mancha de inundação e regra operativa não localizados. Rota: ficha completa no SNISB e SP Águas.
- `barragem.lacunas`: A telemetria do rio Piagui (ANA 58212150, página Rios e Represas) mede o rio, não o nível da barragem.

| Campo/bloco | Valor (resumo) | Fonte no JSON | Origem da citação | Página/artigo | Status |
|---|---|---|---|---|---|
| `arroz.colunas` | ano; area_colhida_ha; producao_t; rendimento_kg_ha; participacao_sp_pct | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.nota_iea` | O IEA/CATI mede a regional de Guaratinguetá, não o município: 43,74% da produção estadual na safra 2024/25. Recorte diferente da PAM municipal (25,4% … | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.ranking_2025[0]` | Guaratinguetá; 13451 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.ranking_2025[1]` | Iguape; 8775 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.ranking_2025[2]` | Roseira; 7920 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.ranking_2025[3]` | Tremembé; 2800 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.ranking_2025[4]` | Canas; 2400 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.rendimento_sp_2025_kg_ha` | 5189 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.serie[0]` | 2010; 2071; 9910; 4785; 11.7 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.serie[1]` | 2015; 2700; 17820; 6600; 28.7 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.serie[2]` | 2020; 2100; 17220; 8200; 29.2 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.serie[3]` | 2022; 2100; 13890; 6614; 24.5 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.serie[4]` | 2023; 2100; 13413; 6387; 28.2 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.serie[5]` | 2024; 2100; 13413; 6387; 25.7 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.serie[6]` | 2025; 2100; 13451; 6405; 25.4 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `arroz.valor_2025_mil_reais` | 21522 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `barragem.divergencia` | O uso cadastral 'paisagismo' no SNISB não descreve a função histórica da estrutura, que sustenta o perímetro irrigado do Piagui. Divergência declarada… | SNISB | citação dentro do próprio campo | não consta | documento no JSON; página não consta (lacuna de página) |
| `barragem.empreendedor` | Agência de Águas do Estado de São Paulo — SP Águas | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `barragem.impacto` | Sustenta o perímetro irrigado de cerca de 1.300 ha e mais de 100 famílias, a maior produção municipal de arroz do Estado, segurança hídrica e acesso a… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `barragem.lacunas` | Altura, volume, cota, categoria de risco (CRI) e dano potenc…; Plano de segurança, mancha de inundação e regra operativa nã…; A telemetria do rio Piag… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `barragem.nome` | Barragem Piagui | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `barragem.origem` | Decreto estadual nº 43.857, de 26/09/1964: desapropriação de gleba de cerca de 37 ha ao norte da cidade, pelo DAEE, para a construção da Barragem do R… | Decreto estadual nº 43.857, de 26/09/1964 | citação dentro do próprio campo | não consta | documento no JSON; página não consta (lacuna de página) |
| `barragem.uso_cadastral_snisb` | paisagismo | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `indicadores[0].confianca` | alta | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].decisao` | Política agrícola e segurança alimentar regional | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].fontes` | IBGE/SIDRA, PAM tabela 1612, 2025 | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].formula` | Produção municipal (PAM) ÷ produção do Estado (PAM) | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].limitacao` | Área colhida municipal repetida sugere estimativa; PAM é anual, com defasagem de publicação. | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].nome` | Participação no arroz paulista | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].valor` | 25,4% em 2025 (13.451 t de 52.914 t) | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].confianca` | alta | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].decisao` | Competitividade e assistência técnica | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].fontes` | IBGE/SIDRA, PAM tabela 1612, 2025 | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].formula` | Rendimento municipal ÷ rendimento médio paulista | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].limitacao` | Dois ciclos ao ano no pôlder podem inflar a área colhida frente à área física. | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].nome` | Produtividade relativa do arroz | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].valor` | 6.405 ÷ 5.189 kg/ha = 1,23 em 2025 | IBGE/SIDRA, PAM tabela 1612, 2025 | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].confianca` | média | Prefeitura/CATI 2018–2021; tabela DAEE 2000 | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].decisao` | Preservação do último pôlder paulista e outorga | Prefeitura/CATI 2018–2021; tabela DAEE 2000 | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].fontes` | Prefeitura/CATI 2018–2021; tabela DAEE 2000 | Prefeitura/CATI 2018–2021; tabela DAEE 2000 | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].formula` | Área cultivada/outorgada ÷ área do pôlder | Prefeitura/CATI 2018–2021; tabela DAEE 2000 | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].limitacao` | Recortes e anos diferentes; atualizar com CATI/Coopavalpa. | Prefeitura/CATI 2018–2021; tabela DAEE 2000 | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].nome` | Área irrigada do pôlder Piagui | Prefeitura/CATI 2018–2021; tabela DAEE 2000 | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].valor` | 1.300 ÷ 2.200 ha = 59% (2018–2021) | Prefeitura/CATI 2018–2021; tabela DAEE 2000 | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].confianca` | baixa | Outorga coletiva; ANA 58212150; Plano de Bacia UGRHI 02 | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].decisao` | Outorga e conflito irrigação × abastecimento futuro no Piagui | Outorga coletiva; ANA 58212150; Plano de Bacia UGRHI 02 | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].fontes` | Outorga coletiva; ANA 58212150; Plano de Bacia UGRHI 02 | Outorga coletiva; ANA 58212150; Plano de Bacia UGRHI 02 | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].formula` | Demanda do perímetro irrigado ÷ vazão de referência do rio Piagui | Outorga coletiva; ANA 58212150; Plano de Bacia UGRHI 02 | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].limitacao` | Vazão outorgada e regra operativa da barragem não localizadas. | Outorga coletiva; ANA 58212150; Plano de Bacia UGRHI 02 | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].nome` | Dependência hídrica do arroz | Outorga coletiva; ANA 58212150; Plano de Bacia UGRHI 02 | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].valor` | não calculável hoje | Outorga coletiva; ANA 58212150; Plano de Bacia UGRHI 02 | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `polder.area_cultivada_ha` | 1300 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `polder.area_polder_ha` | 2200 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `polder.diques_m` | 6510 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `polder.familias_outorga` | mais de 100 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `polder.outorga` | Outorga coletiva do Perímetro Irrigado do Piagui desde 2018, considerada inédita em São Paulo (Prefeitura, out/2018). | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `polder.produtividade_t_ha` | média de 7 t/ha, já chegou a 9 t/ha (CATI, 2021); dois plantios ao ano por irrigação (APTA, 2020) | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `polder.produtores_coopavalpa` | 70 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `polder.sistema_regional` | A partir de 1951 o DAEE retificou meandros do Paraíba e projetou 42 pôlderes para cerca de 34.000 ha; a tabela oficial de 2000 lista 15 pôlderes e 13.… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `polder.ultimo_sp` | A Colônia Piagui é o último sistema de pôlder do Estado de São Paulo (CATI/CDRS, 11/11/2021; APTA, 02/10/2020), construído na década de 1960 para arro… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |

## Jardim Rony e o pôlder urbano — `data/jardim-rony.json`

- SHA-256 do JSON: `494a0e3534ae4589cb434fc1bf8200a560c1b87ed475676a8d909ced669fcd23`
- meta.fonte (arquivo inteiro): Decreto Estadual nº 2.914/1973 (DOE 29/11/1973); Decreto Municipal nº 1.426/1974 (criação do loteamento Jardim Rony); DOE 18/07/1997 (autorização do convênio, Processo DAEE-44.248-95); Convênio DAEE 97/34/00303.7 (DOE 22/11/1997); DOE 06/05/1970; prancha DAEE T.1.299; relatório fotográfico 2024; Ofícios CVNF 401/2021, 066/2023 e 232/2026; Plano de Macrodrenagem R05 (2023); SP Águas/Semil (13/03/2026)
- meta.cobertura: Pôlder urbano do Jardim Rony, Parque das Árvores e Loteamento do Nino
- meta.periodo: 1930–2026
- meta.gerado_em: 2026-12-28
- meta.ressalvas: Relatório de reunião não considerado, por determinação do autor. Jornal de 1991 e licitação de 1978 com leitura parcial: números deles não são publicados. Capacidade de bombeamento, cotas e área protegida não estão legíveis nos documentos — lacunas declaradas.
- Campos/blocos listados: 81 (6 com documento+página/artigo, 59 com documento sem página, 16 em lacuna declarada)

Lacunas já declaradas no JSON:
- `lacunas`: Capacidade de bombeamento (m³/s), número e potência atuais das bombas: não legíveis nos documentos.
- `lacunas`: Cotas dos diques e da casa de bombas, área e população protegidas: não localizadas.
- `lacunas`: Limiar de nível do Paraíba/ribeirão em que começa o retorno ao bairro: sem documento.
- `lacunas`: Alagamentos históricos datados do bairro: não sistematizados nestes documentos. Rota: Defesa Civil e Plano de Macrodrenagem completo.
- `lacunas`: Planta e memorial descritivo do Processo Administrativo nº L.23618 (perímetro original do loteamento de 1974) não localizados; a cópia do Decreto Municipal nº 1.426/1974 salta da alínea d) para f) no art. 5º — conferir cópia integral antes de afirmar ausência de exigência de drenagem pluvial.
- `drenagem_bombas.lacunas`: Coordenadas recebidas em 28/12/2026 e camada publicada nos Mapas Temáticos; Bomba 1/2/3 sem nome confirmado (Zezinho/Ganiza/Shopping aguardando o autor).
- `drenagem_bombas.lacunas`: Capacidade das bombas atuais não declarada; responsável pela operação e limiar de acionamento não constam.
- `drenagem_bombas.lacunas`: O Loteamento do Nino não é citado no relatório de situação.

| Campo/bloco | Valor (resumo) | Fonte no JSON | Origem da citação | Página/artigo | Status |
|---|---|---|---|---|---|
| `drenagem_bombas.dependencia` | Tamandaré, Jardim Primavera e Chácaras Agrícolas dependem de bomba acionada por trator, sem motor fixo: dependência operacional maior em evento noturn… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `drenagem_bombas.estado` | Tudo funcional em 09/11/2026, exceto o diesel do Zezinho, em manutenção. Painel de entrada de energia do Ganiza extremamente precário; no Jardim Rony,… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `drenagem_bombas.indicadores[0].confianca` | média | Relatório de situação de drenagem, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[0].decisao` | Onde reforçar antes da estação chuvosa | Relatório de situação de drenagem, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[0].fontes` | Relatório de situação de drenagem, 09/11/2026 | Relatório de situação de drenagem, 09/11/2026 | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[0].formula` | Pontos funcionais ÷ total de pontos, na data da situação | Relatório de situação de drenagem, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[0].limitacao` | Foto de um dia; estado muda com manutenção e evento. | Relatório de situação de drenagem, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[0].nome` | Prontidão do bombeamento | Relatório de situação de drenagem, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[0].valor` | 8 de 9 funcionais em 09/11/2026 (diesel do Zezinho em manutenção) | Relatório de situação de drenagem, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[1].confianca` | média | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[1].decisao` | Risco operacional em evento noturno ou simultâneo | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[1].fontes` | Relatório de situação, 09/11/2026 | Relatório de situação, 09/11/2026 | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[1].formula` | Pontos sem motor elétrico fixo ÷ total | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[1].limitacao` | Capacidade atual das bombas não declarada. | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[1].nome` | Dependência de trator/diesel | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[1].valor` | 3 de 9 só com trator (Tamandaré, Primavera, Chácaras Agrícolas) | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[2].confianca` | média | Propostas Itubombas e Tecmag/WEG, out–nov/2026 | campo fonte do bloco `drenagem_bombas.indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[2].decisao` | Aluguel 2027 × compra 2028 dos conjuntos de 800 m³/h | Propostas Itubombas e Tecmag/WEG, out–nov/2026 | campo fonte do bloco `drenagem_bombas.indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[2].fontes` | Propostas Itubombas e Tecmag/WEG, out–nov/2026 | Propostas Itubombas e Tecmag/WEG, out–nov/2026 | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[2].formula` | Custo e prazo por local crítico | Propostas Itubombas e Tecmag/WEG, out–nov/2026 | campo fonte do bloco `drenagem_bombas.indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[2].limitacao` | Orçamento, não contrato; execução a conferir. | Propostas Itubombas e Tecmag/WEG, out–nov/2026 | campo fonte do bloco `drenagem_bombas.indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[2].nome` | Reforço planejado | Propostas Itubombas e Tecmag/WEG, out–nov/2026 | campo fonte do bloco `drenagem_bombas.indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[2].valor` | 2027 aluguel ≈ R$ 500 mil/4 meses; 2028 compra ≈ R$ 1 milhão | Propostas Itubombas e Tecmag/WEG, out–nov/2026 | campo fonte do bloco `drenagem_bombas.indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[3].confianca` | média | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[3].decisao` | Cobrar botoeira, linha nova e comporta do ribeirão | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[3].fontes` | Relatório de situação, 09/11/2026 | Relatório de situação, 09/11/2026 | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[3].formula` | Ações com prazo vencido sem cumprimento registrado | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[3].limitacao` | Cumprimento posterior não registrado nesta captura. | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[3].nome` | Pendências vencidas do Jardim Rony | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.indicadores[3].valor` | prazo 31/10/2026 vencido | Relatório de situação, 09/11/2026 | campo fonte do bloco `drenagem_bombas.indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `drenagem_bombas.lacunas` | Coordenadas recebidas em 28/12/2026 e camada publicada nos M…; Capacidade das bombas atuais não declarada; responsável pela…; O Loteamento do Nino não… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `drenagem_bombas.leitura` | A cidade tem nove pontos de bombeamento de drenagem urbana. O Polder Rony é o mais forte, com 2 motores elétricos de 40 CV e 2 bombas, em linha separa… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `drenagem_bombas.pendencias_rony` | Ações no Jardim Rony com prazo de 31/10/2026 sem cumprimento registrado: trocar botoeira, construir linha nova de drenagem e nova comporta para o ribe… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `drenagem_bombas.pontos` | Zezinho; Ganiza; Shopping; Parque das Árvores; Jardim Rony; Polder Rony; Jardim Primavera; Chácaras Agrícolas; Tamandaré | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `drenagem_bombas.reforco` | Quatro locais críticos (Ganiza, Zezinho, Jardim Rony e Parque das Árvores) receberiam conjuntos de 800 m³/h: em 2027, aluguel de 4 conjuntos diesel po… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `drenagem_bombas.situacao` | 09/11/2026 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `historico[0]` | Década de 1930; Início do Programa de Desenvolvimento Hídrico da Bacia do Pa… | Ofício 066/2023, p.1 | último elemento do item (citação no JSON) | p.1 | documento + página/artigo no JSON |
| `historico[1]` | 1970; 41 pôlderes projetados no trecho paulista do Paraíba, 17 em … | DOE 06/05/1970, p.2 | último elemento do item (citação no JSON) | p.2 | documento + página/artigo no JSON |
| `historico[2]` | 24/11/1973; Decreto Estadual nº 2.914 inicia o Polder Guaratinguetá: des… | DOE 29/11/1973, p.8 | último elemento do item (citação no JSON) | p.8 | documento + página/artigo no JSON |
| `historico[3]` | 25/11/1974; Decreto Municipal nº 1.426 aprova o loteamento Jardim Rony n… | Decreto Municipal nº 1.426/1974, fls. 01–03 (Processo Administrativo nº L.23618) | último elemento do item (citação no JSON) | fls. 01–03 | documento + página/artigo no JSON |
| `historico[4]` | 1978; Concorrência do DAEE para fornecimento de bombas aos pôldere… | DOE 15/12/1978 | último elemento do item (citação no JSON) | não consta | documento no JSON; página não consta (lacuna de página) |
| `historico[5]` | 1997–2002; Autorização governamental em 18/07/1997 (Processo DAEE-44.24… | DOE 18/07/1997 (autorização); DOE 22/11/1997, p.225 (extrato); Ofícios 401/2021 e 066/2023 | último elemento do item (citação no JSON) | p.225 | documento + página/artigo no JSON |
| `historico[6]` | 2021; Erosão no talude do ribeirão Guaratinguetá junto ao bairro v… | Ofícios 401/2021 e 066/2023 | último elemento do item (citação no JSON) | não consta | documento no JSON; página não consta (lacuna de página) |
| `historico[7]` | 2023; Plano de Macrodrenagem (R05) descreve o sistema: diques do J…; Macrodrenagem R05, jun/2023 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `historico[8]` | 2024; Casa de bombas em operação com bomba temporária de época de … | Relatório fotográfico 2024, p.1 | último elemento do item (citação no JSON) | p.1 | documento + página/artigo no JSON |
| `historico[9]` | 2026; Galeria pluvial do bairro reconstruída após colapso nas ench… | Ofício 232/2026; SP Águas/Semil, 13/03/2026 | último elemento do item (citação no JSON) | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].confianca` | alta | Convênio 97/34/00303.7; Ofícios 401/2021 e 066/2023 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].decisao` | Regularização DAEE/SP Águas × município | Convênio 97/34/00303.7; Ofícios 401/2021 e 066/2023 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].fontes` | Convênio 97/34/00303.7; Ofícios 401/2021 e 066/2023 | Convênio 97/34/00303.7; Ofícios 401/2021 e 066/2023 | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].formula` | Anos desde o vencimento do convênio sem prorrogação registrada | Convênio 97/34/00303.7; Ofícios 401/2021 e 066/2023 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].limitacao` | Pode existir instrumento novo não localizado nos documentos consultados. | Convênio 97/34/00303.7; Ofícios 401/2021 e 066/2023 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].nome` | Governança do pôlder | Convênio 97/34/00303.7; Ofícios 401/2021 e 066/2023 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[0].valor` | desde nov/2002 | Convênio 97/34/00303.7; Ofícios 401/2021 e 066/2023 | campo fonte do bloco `indicadores[0]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].confianca` | média | ANA, CEMADEN, INMET | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].decisao` | Comunicação preventiva ao bairro | ANA, CEMADEN, INMET | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].fontes` | ANA, CEMADEN, INMET | ANA, CEMADEN, INMET | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].formula` | Percentil do Paraíba + chuva local 24/72 h (mesma regra da leitura cruzada) | ANA, CEMADEN, INMET | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].limitacao` | Sem limiar calibrado do retorno das águas no bairro; é régua de risco, não previsão de alagamento. | ANA, CEMADEN, INMET | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].nome` | Pressão de cheia combinada | ANA, CEMADEN, INMET | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[1].valor` | ver página Hoje e Rios e Represas | ANA, CEMADEN, INMET | campo fonte do bloco `indicadores[1]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].confianca` | média-baixa | Defesa Civil, CEMADEN, ANA, SP Águas | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].decisao` | Obra de recomposição do pôlder e alerta | Defesa Civil, CEMADEN, ANA, SP Águas | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].fontes` | Defesa Civil, CEMADEN, ANA, SP Águas | Defesa Civil, CEMADEN, ANA, SP Águas | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].formula` | Alagamentos registrados × chuva 24 h × nível do Paraíba, antes/depois da obra | Defesa Civil, CEMADEN, ANA, SP Águas | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].limitacao` | Série de eventos do bairro não sistematizada; capacidade de bombeamento não localizada. | Defesa Civil, CEMADEN, ANA, SP Águas | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].nome` | Proteção do bairro | Defesa Civil, CEMADEN, ANA, SP Águas | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[2].valor` | não calculável hoje | Defesa Civil, CEMADEN, ANA, SP Águas | campo fonte do bloco `indicadores[2]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].confianca` | baixa | Registro operacional DAEE/SP Águas (não localizado) | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].decisao` | Manutenção e energia da casa de bombas | Registro operacional DAEE/SP Águas (não localizado) | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].fontes` | Registro operacional DAEE/SP Águas (não localizado) | Registro operacional DAEE/SP Águas (não localizado) | campo fonte do próprio bloco | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].formula` | Dias/ano com bomba acionada e nível na régua do piscinão (0–3 m) | Registro operacional DAEE/SP Águas (não localizado) | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].limitacao` | Exige registro de operação hoje inexistente em fonte aberta. | Registro operacional DAEE/SP Águas (não localizado) | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].nome` | Dependência das bombas | Registro operacional DAEE/SP Águas (não localizado) | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `indicadores[3].valor` | sem registro operacional público | Registro operacional DAEE/SP Águas (não localizado) | campo fonte do bloco `indicadores[3]` | não consta | documento no JSON; página não consta (lacuna de página) |
| `lacunas` | Capacidade de bombeamento (m³/s), número e potência atuais d…; Cotas dos diques e da casa de bombas, área e população prote…; Limiar de nível do Paraí… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `leitura` | O Jardim Rony fica em várzea baixa protegida por diques e bombeamento. O pôlder não acabou sob o bairro: ele virou sistema urbano de macrodrenagem. O … | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `sistema.area_polder_urbano_ha` | 212 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `sistema.casa_de_bombas` | Prancha DAEE/GEVAP/SVP T.1.299: transformador de 112,5 kVA, quadro de comando e 4 conjuntos motor-bomba em planta. Em 2024: bomba temporária sazonal, … | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `sistema.diques_m` | 4450 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `sistema.governanca` | Convênio de operação/manutenção vencido em novembro de 2002 sem prorrogação registrada; DAEE/SP Águas é o responsável legal pela área e o município ac… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `sistema.nota_area` | 212 ha e 4.450 m de diques são da tabela oficial de pôlderes de 2000 (Paes Junior & Simões, 2006) para o 'Polder Guaratinguetá'. O nome 'Guaratinguetá… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |

## Plano Diretor (LC 56/2022) — `data/plano-diretor.json`

- SHA-256 do JSON: `6e487a5f077d433a4a546d31c2a2143b6a86cd03630a8b17654ceaa897522026`
- meta.fonte (arquivo inteiro): Lei Complementar nº 056, de 18/07/2022 (Plano Diretor de Guaratinguetá), texto integral e mapas anexos; LC 23/06 (plano de 2006, revogado)
- meta.cobertura: Macrozoneamento, zoneamento, diretrizes e prazos da lei
- meta.periodo: vigência 2022–2032
- meta.gerado_em: 2026-12-28
- meta.ressalvas: A numeração dos anexos no texto da lei não bate com a lista do art. 290 (Anexo I é macrozonas no art. 176 e Expansão Urbana no art. 290) — divergência interna declarada. Diretrizes são qualitativas, sem limiares numéricos.
- Campos/blocos listados: 43 (10 com documento+página/artigo, 2 com documento sem página, 31 em lacuna declarada)

| Campo/bloco | Valor (resumo) | Fonte no JSON | Origem da citação | Página/artigo | Status |
|---|---|---|---|---|---|
| `diretrizes[0]` | Saneamento e drenagem | Universalização, recuperação de mananciais e proteção de nascentes (arts. 81–88). | último elemento do item (citação no JSON) | arts. 81–88 | documento + página/artigo no JSON |
| `diretrizes[1]` | Risco; Áreas de risco, inundação e alagamento citados sem limiares … | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `diretrizes[2]` | Meio ambiente | Recuperação ambiental, fundo municipal, áreas verdes e unidades de conservação (arts. 73–80). | último elemento do item (citação no JSON) | arts. 73–80 | documento + página/artigo no JSON |
| `diretrizes[3]` | Mobilidade | Deslocamentos seguros, transporte público, acessibilidade e iluminação (arts. 89–97). | último elemento do item (citação no JSON) | arts. 89–97 | documento + página/artigo no JSON |
| `diretrizes[4]` | Habitação; Interesse social, regularização fundiária inclusive em áreas… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `indicadores[0].confianca` | alta no prazo, média na entrega | LC 56/2022, art. 289; Diário Oficial e Câmara para a entrega | campo fonte do bloco `indicadores[0]` | art. 289 | documento + página/artigo no JSON |
| `indicadores[0].decisao` | Cobrar o planejamento que a própria lei mandou fazer | LC 56/2022, art. 289; Diário Oficial e Câmara para a entrega | campo fonte do bloco `indicadores[0]` | art. 289 | documento + página/artigo no JSON |
| `indicadores[0].fontes` | LC 56/2022, art. 289; Diário Oficial e Câmara para a entrega | LC 56/2022, art. 289; Diário Oficial e Câmara para a entrega | campo fonte do próprio bloco | art. 289 | documento + página/artigo no JSON |
| `indicadores[0].formula` | Itens do art. 289 entregues ÷ itens com prazo vencido | LC 56/2022, art. 289; Diário Oficial e Câmara para a entrega | campo fonte do bloco `indicadores[0]` | art. 289 | documento + página/artigo no JSON |
| `indicadores[0].limitacao` | Cumprimento não verificado nesta captura; o Plano de Macrodrenagem de 2024 existe (R09), os demais aguardam conferência. | LC 56/2022, art. 289; Diário Oficial e Câmara para a entrega | campo fonte do bloco `indicadores[0]` | art. 289 | documento + página/artigo no JSON |
| `indicadores[0].nome` | Cumprimento de prazos do Plano Diretor | LC 56/2022, art. 289; Diário Oficial e Câmara para a entrega | campo fonte do bloco `indicadores[0]` | art. 289 | documento + página/artigo no JSON |
| `indicadores[0].valor` | prazos vencidos desde jan/2023–jul/2024; entrega a conferir item a item | LC 56/2022, art. 289; Diário Oficial e Câmara para a entrega | campo fonte do bloco `indicadores[0]` | art. 289 | documento + página/artigo no JSON |
| `lei.data` | 18/07/2022 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `lei.numero` | Lei Complementar nº 056/2022 | Lei Complementar nº 056/2022 | citação dentro do próprio campo | não consta | documento no JSON; página não consta (lacuna de página) |
| `lei.revisao_ate` | 2032 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `lei.revoga` | LC 23/06 (Plano Diretor de 2006) | LC 23/06 (Plano Diretor de 2006 | citação dentro do próprio campo | não consta | documento no JSON; página não consta (lacuna de página) |
| `lei.vigencia_anos` | 10 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `macrozonas` | Qualificação Rural; Qualificação Urbana | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[0]` | I; Expansão da Área Urbana; 1:20.000; Macrozonas urbana/rural, área urbana atual e expansão propos… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[1]` | II; Anel Viário; 1:20.000; Anel viário a executar (30.368,05 m), ferrovia e vias com ad… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[2]` | III; Unidades Educacionais Públicas; 1:20.000; Escolas municipais, estaduais e instituições, lista numerada | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[3]` | IV; Unidades de Saúde Pública; 1:20.000; Hospitais, UBS/ESF e CRAS/CREAS, lista de 30 unidades | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[4]` | V; Planta de Loteamentos; 1:20.000; Loteamentos e bairros antigos e novos sobre expansão urbana … | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[5]` | VI; Divisão de Zonas; 1:20.000; Zonas geográficas Norte, Sul, Leste, Oeste e Centro — NÃO é … | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[6]` | VII; Centro Histórico; 1:2.500; Perímetro do Centro Histórico | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[7]` | VIII; Proteção de Mananciais; 1:80.000; APAs, perímetros e principais afluentes | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[8]` | IX; Parques e Bosques; 1:20.000; 14 parques e bosques, existentes e propostos | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[9]` | X; Unidades Esportivas de Lazer; 1:20.000; Cerca de 38 áreas de esporte e lazer | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_anexos[10]` | XI; Atrativos Turísticos; 1:60.000; 22 pontos numerados | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `mapas_nota` | Os 11 mapas anexos estão no PDF da Câmara (págs. 110–120), desenho vetorial nas pranchas 1:20.000 com grade UTM SIRGAS-2000; ajuste pela grade com res… | — | — | págs. 110–120 | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `prazos_art289[0]` | Plano de mobilidade; 6 meses; jan/2023 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `prazos_art289[1]` | Lei de Uso e Ocupação do Solo; 18 meses (art. 201 fala em 24 — divergência); jan/2024 | — | — | art. 201 | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `prazos_art289[2]` | Plano de Habitação; 18 meses; jan/2024 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `prazos_art289[3]` | Plano de Macrodrenagem e Saneamento; 18 meses; jan/2024 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `prazos_art289[4]` | Meio ambiente e manejo de UCs; 18 meses; jan/2024 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `prazos_art289[5]` | Desenvolvimento econômico; 24 meses; jul/2024 | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `zonas_especiais[0]` | ZEPAC; patrimônio cultural | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `zonas_especiais[1]` | ZEIT; turismo | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `zonas_especiais[2]` | ZEPAM; proteção ambiental — Mata Atlântica, mananciais, biodiversid… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `zonas_especiais[3]` | ZEUC; urbanização controlada | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `zonas_especiais[4]` | ZEIS; interesse social, 4 categorias, inclui reassentamento de áre… | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `zonas_especiais[5]` | ZEIAP; aeroportuária | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
| `zonas_urbanas` | Central; Residencial; Uso Misto; Desenvolvimento Econômico; Institucional; Militar/Aeroportuária (EEAR e Aeroporto Edu Chaves) | — | — | não consta | LACUNA: sem fonte por campo no JSON (só a meta.fonte do arquivo; documento+página não constam) |
