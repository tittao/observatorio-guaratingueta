# Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá

Aplicação web estática de inteligência territorial e climática do município, para uso operacional da
Secretaria de Obras e Serviços Municipais, de outros órgãos e consulta cidadã. Autor: Cristoferson Vila Nova Fontes. Licença MIT.

**Versão v1.17 Beta, de 29/12/2026.** Página Desigualdades (`racismo.html`, `data/racismo.json`; chamou-se Racismo estrutural até a v1.16, e o racismo estrutural segue como eixo analítico fundamentado no texto dela): censos de 1872, 2010 e 2022 conferidos no SIDRA com a categoria de cada época, mecanismos documentados de escravidão, abolição sem reparação, imigração seletiva e reclassificação censitária, linha do tempo com fonte e certeza, 14 estudos locais e regionais rotulados por recorte e teste de racismo ambiental com desenho completo e veredito inconclusivo declarado por falta de cor ou raça por setor. Páginas Saúde e Educação integradas de verdade ao menu, aos relatórios, ao Worker e aos cruzamentos. Fontes novas do levantamento de redes de 29/12/2026 em `data/fontes-novas.json`: Hub de Segurança Hídrica da SP Águas, boletim ANA SAR, SIGA CEIVAP e Monitorar, SNISB, ANEEL SIGA, cartas de suscetibilidade SGB com IPT, AdaptaBrasil, Sisagua, CEMADEN além do pluviômetro, nova API do HidroWeb, ONS em dados abertos, S2iD e CETESB InfoÁguas, SIMQUA e QUALAR, cada uma com estado de integração, licença e limitação. Divergência do SINISA resolvida em público: vale o oficial de referência 2024 com hash; valores ditos de 2025 de fonte secundária não confirmados ficam fora dos painéis. Estudos passam a 47, com 8 novos de história, escravidão, pós abolição, jongo do Tamandaré, educação étnico racial e método de segregação, todos cruzados. Relatórios passam a 30 em 13 categorias, com a categoria História, raça e justiça territorial. Diretriz acadêmica aplicada aos documentos novos: metodologia verificável, bibliografia potente e sem travessões no meio do texto.

**Novidade da v1.17 (reforma visual e de conteúdo):** sistema de cores por tema com identidade visual por página; todo cartão principal com gráfico (barras comparativas, rosca, linha de série ou medidor) e frase de contexto em linguagem comum, com o título dizendo o que o número significa; mapas temáticos dentro das páginas, com as escolas municipais na página Educação e os equipamentos de saúde CNES na página Saúde, por geocodificação declarada dos endereços oficiais; correção do vínculo da vazão do rio Piagui (ANA 58212150) com a série do próprio snapshot e bloco novo da CGH Sodré (ANEEL SIGA e SNISB); Dashboard refeito no mesmo padrão, sobre o registro canônico e o motor de indicadores da v1.16, que ganham contexto e gráfico por indicador.

**Novidade da v1.16 (reforma estrutural):** fundação de dados com registro canônico (`data/canonico.json`, gerado por `scripts/gerar_canonico.py`) e motor de indicadores (`data/motor-indicadores.json`) consumidos por páginas, Dashboard, relatórios e Worker, de modo que divergência entre página e IA vira impossível por construção; catálogo em perfil DCAT-BR (`data/catalogo-dcat.jsonld`); frescor por fonte (`data/frescor.json`); matriz pública de cruzamentos (`data/matriz-cruzamentos.json`); Dashboard reconstruído como vitrine integral com três densidades de leitura (cidadão, gestor e técnico) sobre os mesmos números; padrão visual novo com símbolo % e barras de comparação, detalhe técnico recolhível; fusões de Rio Paraíba vivo em Rios e de Conecte sua IA em Metodologia; simulação como modo de análise de Mapas e incorporada às páginas temáticas (Mottas com o perfil censitário da mancha C1 calculado); Meu bairro aposentado com o explorador por bairro migrado para Território; menus reorganizados com critério declarado; Saúde e Educação com séries reais de DATASUS e INEP; Worker com registro canônico e regra de precedência, testado por bateria de perguntas de ouro (`scripts/teste_ia_ouro.py`).

**Novidade da v1.15.1:** o Censo Demográfico 2022 por setor censitário entrou processado (`data/censo-setores.json`, `data/geografia/setores-2022.geojson`, scripts em `scripts/censo2022/`): 251 setores definitivos com cor ou raça, renda do responsável, água, esgoto e alfabetização, cruzados com risco do IG, mancha dos Mottas C1, altitude e distância ao rio. O teste de racismo ambiental desenhado na v1.15 foi executado: desproporção bruta de exposição a inundação (razão de risco 1,33) e a escorregamento (1,42), mancha dos Mottas em direção contrária (0,86), efeito independente não demonstrado no modelo ajustado (p igual a 0,58) e veredito inconclusivo mantido, agora com a conta aberta. Déficits raciais medidos no mesmo Censo: esgoto em rede 86,88 contra 90,12 por cento e analfabetismo de 15 anos ou mais 2,75 contra 1,58 por cento, sempre negros contra brancos. MUNIC 2024 catalogada com a linha de Guaratinguetá extraída, SINISA 2024 confirmado completo nos quatro módulos e PNAD Contínua citada só como contexto estadual e nacional, sem representatividade municipal.


Antes, v1.14 Beta, de 28/12/2026. Página própria de Estudos Acadêmicos (`estudos.html`) com 39 estudos (15 novos UNESP/FEG) cruzados com dados atuais, busca/filtro por tema e links bidirecionais; conteúdo técnico do Parque das Nascentes como fonte em mata/água/território. Antes, v1.13 Beta: estudos cruzados; v1.12 Beta: header e relatórios; Página histórica “O Vale que foi desenhado” (`historia-vale.html`, `data/historia-vale.json`): SVP/DAEE, pôlderes planejado×executado, retificação, mito×fato holandês, Piagui×Jardim Rony e efeitos hoje em vazão/alagamento/semáforos; página `extracao-areia.html` (`data/areia.json`): cavas Roseira–Guaratinguetá, CETESB/ANM, calha, fiscalização, PRAD e cruzamentos com leitura permitida/proibida; conexões em Piagui, Jardim Rony, Rios e Rio Paraíba vivo. Antes, v1.10 Beta, frente C (artigo e reprodutibilidade): `CITATION.cff`, `DATA_LICENSE.md` separando MIT do código das licenças dos dados por fonte, `scripts/reproduzir_artigo.py` regenerando tabelas/figuras do artigo a partir dos JSON versionados com manifesto SHA-256 e conferência automática, `docs/artigo-roteiro.md`, `docs/reprodutibilidade.md` com pacote congelado e passo a passo Zenodo/DOI (a executar pelo autor), proveniência versionada de Mottas/Piagui/Jardim Rony/Plano Diretor (`scripts/proveniencia_tematicos.py`, `docs/proveniencia-tematicos.md`) e links na Metodologia.

Versão v1.9 Beta, de 28/12/2026. Frente B de validação: QC, hindcast, ERA5/Open-Meteo × ANA, correlação pré-branqueada e motor único de decisão.

Versão v1.8 Beta, de 28/12/2026. Frente A (conteúdo estático e documentação, a partir do
cruzamento da auditoria externa de 28/12/2026): cada página gerada traz meta description,
Open Graph/Twitter, canonical, JSON-LD e resumo estático `<noscript>` (título, descrição,
principais temas e aviso de conteúdo dinâmico), tudo gerado por `scripts/gerar_paginas.py`
a partir de `RESUMOS` para não regredir; Metodologia ganhou âncoras estáveis
`#limitacoes`, `#como-citar` e `#governanca` (governança curta na própria página, sem
página nova), ligadas no rodapé de todas as páginas; versões unificadas em v1.8 Beta
neste README, `llms.txt`, `manual-ia.md` e `docs/`, com a metodologia do semáforo
condicional e as limitações registradas em `docs/indicadores-e-cruzamentos.md`.

Versão v1.7 Beta, de 28/12/2026. Reestruturação com muitos dados novos: páginas exclusivas da Barragem Piagui e o arroz (maior produção municipal de SP, último pôlder paulista) e do Jardim Rony e o pôlder urbano (Decreto 2.914/1973, convênio DAEE vencido em 2002, bombas de drenagem com coordenadas), mancha hipotética dos Mottas (cenário C1 do PAE) e macrozonas do Plano Diretor como camadas leves, SINISA direto, inventário SNISB das seis barragens, frota SENATRAN e combustível ANP, internet ANATEL, INPE (PRODES/SISAM/Data Cube/CPTEC; DETER como lacuna estrutural), Plano Diretor LC 56/2022 com prazos do art. 289, indicadores no padrão decisão/fórmula/fontes/confiança/limitação, menu reestruturado (Água, rios e barragens; Território e cidade), camadas dos Mapas Temáticos em menu retrátil agrupado por tema e coletores mensais novos. Auditoria completa antes do zip registrada no relatório da versão.

Versão v1.6 Beta, de 28/12/2026. Correção da auditoria da v1.5 ao vivo: degradação por bloco (um JSON ausente não derruba página nem IA, ausência declarada), pipeline de finanças (`financas.json` gerado dos históricos, IA enxergando finanças), régua única dos Mottas, avisos encerrados fora de vigentes, publicação à prova de deleção de `data/` (checklist + `scripts/conferir_publicacao.py`, coletor commita o que coletou e nunca deleta dado) e ícone do menu Água da cidade.

Versão v1.5 Beta, de 28/12/2026. Correção integral da auditoria interna de 28/12/2026 (47 achados): avisos INMET com vigência calculada no navegador, faixa de defasagem, trava de monotonicidade nos coletores, limiares únicos, dados limpos, acessibilidade, performance e finanças municipais (Siconfi, BCB/IPCA, IBGE).

Versão v1.4 Beta, de 28/12/2026. Página exclusiva da Barragem dos Mottas (PSB 2022, régua visual de risco, datum divergente declarado), régua/alerta do rio Paraíba e conteúdo dos estudos acadêmicos dentro dos painéis.

Versão v1.3 Beta, de 28/12/2026. Fila de correções de 24/12, dashboard em mosaico, Alertas rediagramada, Cronograma por frente de trabalho e botão de correção com envio pelo Worker.

Versão v1.2 Beta, de 24/12/2026. Indicadores municipais (educação, saúde, assistência, segurança,
emprego, infraestrutura e ambiente) cruzados com risco, estudos acadêmicos rotulados, revisão geral e de
relatórios, manual único para IAs com quatro portas (página Conecte sua IA, prompt copiável, `llms.txt`,
comentário no código), correção do timeout da IA com contexto em camadas, botão de correção, história e
conclusão em Metodologia e Fontes e documentação acadêmica em `docs/`.

Versão v1.1 Beta, de 24/12/2026. Menu por categorias com botão HOJE, IA em chat flutuante, log das últimas 5 rodadas de atualização e tabela de fontes com data da última atualização em Metodologia e Fontes, página Baixar dados brutos, botão Cite esta página (ABNT) em todas as páginas e código comentado nas convenções para auditoria.

Versão v1.0, de 24/12/2026. Catálogo de melhorias aprovado incorporado: páginas Meu bairro, Água da
cidade, Obras e planos, Mata e restauração e Rio Paraíba vivo; cards de índice do dia, recorde, Tamandaré
histórico, queimada × umidade, comparador de anos, qualidade da água e metade protegida em APA; relatórios
de bairro, restauração, qualidade da água e ficha territorial v2; camadas novas nos Mapas; IA com as fontes
capturadas no contexto; identidade com logo em header claro e versão em destaque no rodapé.

## Como testar localmente

```bash
cd ~/workspace/observatorio-guaratingueta
python3 scripts/gerar_snapshots.py   # regenera data/*.json a partir do banco de clima
python3 scripts/gerar_fontes.py      # regenera data/fontes.json, catalogo.json e camadas das fontes capturadas
python3 scripts/gerar_paginas.py     # regenera as cascas .html (menu/rodapé) — não editar HTML à mão
python3 scripts/gerar_indice_dados.py # regenera o índice da página Baixar dados brutos
python3 -m http.server 8000
# abrir http://localhost:8000
```

Abrir o HTML direto do disco não funciona: o navegador bloqueia a leitura dos JSON locais.

## Telas

Hoje, Meu bairro, Dashboard (blocos fracionados, um indicador por bloco), Mapas Temáticos, Chuva (série
histórica e comparador de anos), Rios e Represas, Barragem dos Mottas (página exclusiva, PSB 2022), Rio Paraíba vivo, Água da cidade, Alertas e Desastres,
Território, Mata e restauração, Obras e planos, Simulação de exposição (triagem), Cronograma operacional,
Central de Relatórios, Pergunte aos dados e Metodologia e Fontes.

## Dados

Snapshots em `data/*.json`, gerados por `scripts/gerar_snapshots.py` do banco SQLite de clima
(`~/workspace/user/clima/alertas/alertas.db`), cada um com metadados de fonte, período, cobertura e ressalvas:
chuva ANA 58204000 desde 2018 com normais e percentis, CEMADEN 2020–2026 por estação, nível/vazão do Paraíba
e do Piagui, Barragem dos Mottas e Rio Comprido (SIBH), reservatórios ONS com correlação de defasagem,
alertas INMET/Defesa Civil/CEMADEN, desastres do Atlas, ENSO/ONI, ERA5, qualidade do ar CETESB,
queimadas INPE, MapBiomas 1985–2025, população/PIB IBGE, IPVS 2022 e previsões CPTEC/INMET guardadas.
Camadas em `data/geografia/` (geradas por `scripts/gerar_geo.py`): limite, setores 2022, cursos d'água FBDS
com propriedades preservadas, APP, nascentes e suscetibilidade IPT/CPRM 2015 (inundação, enxurrada,
movimento de massa), todas abaixo de 2 MB. Base de mapa OpenStreetMap e satélite Esri, sem chave.

Regras científicas: chuva oficial é medida (ANA/CEMADEN); ERA5/Open-Meteo é modelo rotulado; dia sem leitura
é falha, nunca zero; percentil é da própria série; normal climatológica é referência modelada; simulação é
triagem, não previsão.

## Referências de desenho (ferramentas congêneres estudadas)

- Sala de Situação São Paulo / SP Águas (SIBH, Chuva Agora, Painel de Situação Hídrica): estado atual sempre
  contra referência (ano anterior, média histórica, MLT), estágio nomeado (Normal a Emergência), tabela de
  acompanhamento ao lado do gráfico, sumário executivo com situação, variação e tendência.
- SIGA-CEIVAP (Sala de Situação da bacia do Paraíba do Sul): reservatórios e pontos de monitoramento em
  diagrama da bacia, relatórios diários/semanais, observatório municipal de indicadores.
- CEMADEN: acumulados por janela (1–96 h) por pluviômetro, cruzamento chuva × área de risco × previsão,
  alerta como etapa separada da medição.
- INMET/ANA: aviso com fenômeno, severidade, vigência, riscos e instruções; telemetria com série e cobertura.
- Climate-Data.org / Our World in Data: normal mensal completa, gráfico pequeno por indicador com leitura de uma linha.

Padrões adotados daí: bloco pequeno por indicador com valor, referência, leitura técnica de uma linha, fonte,
período e cobertura; estágio nomeado com critério declarado; tabela junto do gráfico; relatório com situação,
tabelas, conclusão, limitações, referências ABNT em lista e carimbo de emissão.

## Atualização automática

Coleta autônoma no GitHub Actions, sem banco local: os robôs gravam o histórico canônico em
`data/historico/` e regeneram os snapshots `data/*.json` a cada rodada. Cadência **real** (o schedule do
GitHub atrasa; vale a observada, não a do cron): coletor rápido (INMET, CEMADEN, Open-Meteo) com cron
horário e execução a cada **4–7 h**; coletor diário (ANA, SIBH, ONS, CPTEC/INMET, CETESB, INPE, ERA5,
ONI, SAEG, BCB) com cron 05h40 BRT e execução **~12h40 BRT**; coletor mensal (Siconfi) no dia 12.
Detalhe, regras de qualidade e trava de monotonicidade em `docs/coletores.md`.

Publicação manual por zip **nunca leva nem apaga `data/`** (os dados são dos robôs; sobrescrever com a
cópia local já causou rollback e apagar quebrou 14 páginas em 28/12/2026). Antes do push, rode
`python3 scripts/conferir_publicacao.py` e só publique com a conferência aprovada. Checklist completo
em `docs/coletores.md`.
