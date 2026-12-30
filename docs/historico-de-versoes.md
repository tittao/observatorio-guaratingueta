# Histórico de versões e decisões

Autor: Cristoferson Vila Nova Fontes. Licença MIT. Versão documentada: **v1.17 Beta, 29/12/2026**.

- **v0.1 (23/12/2026)** — primeira publicação; reprovada pelo autor (base
  cartográfica com chave, camada com erro, relatórios fracos, dashboard com
  gráfico único gigante). Decisão: reconstruir como observatório geográfico
  e meteorológico robusto, técnico e para decisão.
- **v0.2–v0.5 (23/12/2026)** — popup de estações, previsão de 7 dias, página
  de IA. Decisão: IA sem chave do visitante, via Cloudflare Worker com
  Gemini gratuito e chave em segredo.
- **v0.6 (23/12/2026)** — leitura cruzada com semáforos de risco entregues
  prontos (chuva, alagamento, rio, calor), regras escritas na tela.
- **v0.7 (23/12/2026)** — previsão detalhada por dia, semáforos por dia,
  relatórios em tabelas com ícones, Barragem dos Mottas no boletim.
- **v0.8 (23/12/2026)** — botões PDF/copiar na IA, El Niño explicado,
  abertura comparativa da Chuva, Simulação para leigo, segurança do trabalho
  (NRs) no Cronograma, coluna "Significa risco?", ficha territorial completa,
  relatórios para leigos como regra geral.
- **v0.9 (23/12/2026)** — planos municipais integrados (PMMA, PLANCON
  Tamandaré e Estiagem, abastecimento SAEG, macrodrenagem): camada e card do
  Tamandaré, painel PMMA, abastecimento, queimadas por bairro, IA citando
  documento e página.
- **v1.0 (24/12/2026)** — fontes capturadas (DataGEO, ACEVP, UCs, ottobacias,
  qualidade da água, SAEG mensal), cinco páginas novas, identidade com logo,
  card de autoria e **coletores autônomos** no GitHub Actions com histórico
  canônico no repositório.
- **v1.1 Beta (24/12/2026)** — menu por categorias com botão HOJE, IA em chat
  flutuante, log das últimas rodadas e tabela de fontes com data, Baixar
  dados brutos, Cite esta página (ABNT), código comentado para auditoria.
- **v1.2 Beta (24/12/2026)** — indicadores municipais (educação, saúde,
  assistência, segurança, emprego, infraestrutura, ambiente) cruzados com
  risco e vulnerabilidade; estudos acadêmicos rotulados; revisão geral e de
  relatórios; manual único para IAs com quatro portas (botão, prompt,
  `llms.txt`, comentário no código); correção do timeout da IA com contexto
  em camadas; botão de correção; história e conclusão na página Sobre/
  Metodologia; documentação acadêmica em `docs/`.
- **v1.3 Beta (28/12/2026)** — fila de correções de 24/12 aplicada: respiro
  entre blocos, Tamandaré hoje+histórico num bloco só, queimada e qualidade
  da água lado a lado, APA fechando a página inicial, botão de correção com
  janela flutuante e envio pelo Worker (endpoint `/correcao`, Resend por
  segredo), dashboard refeito em mosaico de painéis de tamanhos variados
  (padrão visual novo), Alertas rediagramada com cards de severidade e
  Cronograma como dashboard interativo por frente de trabalho (céu aberto,
  altura, terra, escavação, pavimentação/cura do asfalto, concreto,
  pintura/sinalização, drenagem), com seletor de dia.

- **v1.4 Beta (28/12/2026)** — página exclusiva da Barragem dos Mottas a
  partir dos quatro volumes do Plano de Segurança da Barragem (2022):
  dashboard, régua visual de risco (cota atual × extravasamento e limiares
  documentados), estrutura, histórico, risco para Guaratinguetá em
  linguagem comum, planejamento urbano e medidas contra enchentes;
  régua/alerta colorido de risco também nos trechos de comportas e vazão
  do rio Paraíba (Rios e Represas e Rio Paraíba vivo); conteúdo dos 24
  estudos acadêmicos dentro dos painéis (achados e números em síntese
  própria, com citação ABNT, acesso/DOI quando houver), não só links;
  logos removidos do corpo das páginas (ficam no header e nos relatórios
  impressos).

- **v1.5 Beta (28/12/2026)** — correção integral da auditoria interna de
  28/12/2026 (47 achados): vigência de avisos INMET calculada no navegador,
  faixa de defasagem, trava de monotonicidade nos coletores, limiares únicos,
  limpeza de dados, acessibilidade, performance e fontes novas (Siconfi,
  BCB/IPCA, IBGE). Zip de publicação nunca leva `data/` volátil.

- **v1.6 Beta (28/12/2026)** — correção da auditoria da v1.5 ao vivo
  (28/12/2026, mesmo dia da publicação): a publicação da v1.5 apagou os
  dados voláteis por ~4 min e a restauração reverteu base nova, então a
  v1.6 fecha as causas — **degradação por bloco, não por página** (um
  JSON ausente apaga só o bloco dele, com a ausência declarada, no site
  e no Worker da IA; antes um 404 derrubava a página/IA inteira),
  **pipeline de finanças** (`data/financas.json` gerado dos históricos
  Siconfi/BCB/IBGE, com versão e data, chaves dinâmicas por
  bimestre/ano e a IA enxergando finanças com fonte/período),
  **régua única dos Mottas** (um só critério de faixa/selo em todas as
  telas, sem divergência entre página, resumo e boletim), avisos INMET
  encerrados fora de vigentes/contexto mesmo com fim futuro, dia do
  limite da IA em America/Sao_Paulo, ícone do menu Água da cidade
  corrigido (`bi-faucet` não existe no Bootstrap Icons 1.11.3;
  `bi-droplet`), coletor que commita o que coletou mesmo com falha
  parcial (sem mascarar a falha) e nunca deleta arquivo de `data/`, e
  checklist de publicação com conferência automática
  (`scripts/conferir_publicacao.py`): zip nunca leva nem apaga `data/`.

- **v1.7.1 Beta (28/12/2026)** — varredura visual completa (24 páginas,
  desktop e celular, navegador headless): cards Queimada/Qualidade da
  água da página inicial deixam de renderizar em colunas estreitas
  (col-lg-6 dentro do mosaico), trava no CSS contra filho de mosaico
  sem span, tabela de valores do gráfico fora do contêiner de altura
  fixa (sobrepunha a leitura), tabelas largas com largura mínima e
  rolagem no celular, mapa da mancha C1 na página dos Mottas
  inicializado de fato (era só o retângulo) e mancha em laranja a
  vermelho forte por profundidade, com legenda.

- **v1.7 Beta (28/12/2026)** — reestruturação pedida pelo autor ("temos
  muitos dados"): páginas Piagui/arroz e Jardim Rony/pôlder urbano
  separadas (bacias e finalidades distintas), bombas de drenagem com
  coordenadas e situação de 09/11/2026, mancha C1 dos Mottas e
  macrozonas/zonas do Plano Diretor como GeoJSON leve com erro
  declarado, SINISA, SNISB, SENATRAN/ANP, ANATEL, INPE/CPTEC e Plano
  Diretor LC 56/2022 integrados com divergências declaradas,
  indicadores de decisão (decisão/fórmula/fontes/confiança/limitação),
  menu reestruturado, camadas dos Mapas em menu retrátil agrupado,
  coletores mensais novos e auditoria completa pré-zip. Lacunas
  estruturais declaradas: DETER sem Mata Atlântica, BDQueimadas
  municipal, CRI/DPA da Piagui, capacidade das bombas, zoneamento
  legal sem polígono.

- **v1.9 Beta (28/12/2026)** — frente B de validação: QC pluviométrico automatizado (suspeitos excluídos de sequência seca/climatologia/recordes, antes/depois), hindcast 2019–2026 com POD/FAR/CSI e sensibilidade ±15%, validação ERA5/Open-Meteo × ANA, correlação montante com pré-branqueamento e estratificação por vertimento, motor único de decisão Hoje×Cronograma×Boletim, `scripts/validacao.py` + `data/validacao.json`.
- **v1.10 Beta (28/12/2026)** — frente C, artigo e reprodutibilidade: `CITATION.cff` (autoria Cristoferson Vila Nova Fontes, sem ORCID inventado), `DATA_LICENSE.md` (MIT código × licenças dados por fonte, cautela onde não confirmada, Mottas uso oficial não republicar), `scripts/reproduzir_artigo.py` (tabelas/figuras CSV+SVG, manifesto SHA-256, conferência 131 itens 0 divergências contra `data/validacao.json`), `docs/artigo-roteiro.md` (recorte hidrometeorológico, números reais v1.9, limitações, periódicos candidatos a conferir), `docs/reprodutibilidade.md` (pacote congelado, hashes, Zenodo/DOI passo a passo para o autor, nenhuma conta criada), proveniência Mottas/Piagui/Rony/Plano Diretor versionada com lacunas declaradas, links na Metodologia. Governança: autor mantém, coleta autônoma, correção pelo botão, changelog neste arquivo.
- **v1.8 Beta (28/12/2026)** — frente A a partir do cruzamento da auditoria
  externa de 28/12/2026 (fila v1.7.2, itens 1 e 6): conteúdo estático mínimo
  por página (meta description, Open Graph/Twitter, canonical, JSON-LD e
  resumo `<noscript>` com título, descrição, temas e aviso de conteúdo
  dinâmico), gerado por `scripts/gerar_paginas.py` (`RESUMOS`) para não
  regredir; âncoras `#limitacoes`, `#como-citar` e `#governanca` em
  Metodologia, com governança curta na própria página e links no rodapé;
  versões unificadas em v1.8 Beta (README, `llms.txt`, `manual-ia.md`,
  `docs/`); metodologia do semáforo condicional e limitações registradas em
  `indicadores-e-cruzamentos.md`. Sem página de notícias, sem índice
  composto novo e sem feed de Defesa Civil sem fonte oficial.

Decisões estruturantes registradas: site estático mantido (ver
[arquitetura.md](arquitetura.md)); histórico canônico versionado no
repositório; dado sem leitura nunca é zero; modelo sempre rotulado; estudo
separado de dado oficial; lacuna declarada com rota, nunca inventada.
- **v1.11 Beta (28/12/2026)** — história e areia: página `historia-vale.html` (SVP/DAEE 1938–2026, planejado 41–42 pôlderes/34–35 mil ha × executado ~14 mil ha, retificação −30%, barragens 4.341,9 hm³, mito×fato holandês, Piagui×Jardim Rony, efeitos em vazão/alagamento/semáforos com interpretação rotulada) e página `extracao-areia.html` (cavas 591→1.726 ha 1993–2003 Reis et al., Roseira 26,8→60,6 ha 2004–2009, CETESB/ANM, calha/freático/turbidez, fiscalização, PRAD, cruzamentos leitura permitida/proibida); dados estáticos `data/historia-vale.json` e `data/areia.json`; conexões em Piagui, Jardim Rony, Rios e Rio Paraíba vivo; IA enxerga os dois temas (Worker a recolocar na Cloudflare).

- **v1.12 Beta (28/12/2026)** — versão discreta no header, correções da revisão v1.11 e 27 relatórios em 12 categorias.
- **v1.13 Beta (28/12/2026)** — 24 estudos cruzados com dados atuais, links bidirecionais, 24/24 em página temática.
- **v1.15 Beta (29/12/2026)** — página Racismo estrutural com censos conferidos no SIDRA (1872: 4.352 escravizados de 20.837; 2022: branca 76.371, parda 34.286, preta 6.925, amarela 405, indígena 56), teste de racismo ambiental com critério publicado e veredito inconclusivo por falta de base racial por setor, correção registrada de que Jardim Rony não é bairro pobre; Saúde e Educação integradas ao menu, relatórios, Worker e cruzamentos; fontes novas do levantamento de redes telemétricas em `data/fontes-novas.json` com estado de integração, licença e limitação, e divergência do SINISA resolvida a favor do oficial de referência 2024; CETESB InfoÁguas, SIMQUA e QUALAR com fila de coletor documentada; 8 estudos novos cruzados, total 47; relatórios 30 em 13 categorias com a nova categoria de raça e justiça territorial; auditoria completa antes do zip.
- **v1.14 Beta (28/12/2026)** — página própria de Estudos Acadêmicos (`estudos.html`, busca/filtro), 15 estudos novos UNESP/FEG incorporados (39 no total) com cruzamentos, e conteúdo técnico do Parque das Nascentes incorporado como fonte nas páginas de mata/água/território, sem página institucional do grupo.

## v1.15.1 Beta, 29/12/2026

Censo 2022 por setor processado e teste de racismo ambiental executado, com veredito inconclusivo fundamentado em números. Páginas Racismo, Território, Saúde, Educação, Metodologia (fontes novas), Estudos (cruzamentos do jongo atualizados) e Relatórios (teste e censos) atualizadas. MUNIC 2024 catalogada, SINISA 2024 conferido completo, PNAD Contínua como contexto sem representatividade municipal. Detalhe em data/censo-setores.json e no relatório de processamento.

- **v1.16 Beta (29/12/2026)** — reforma estrutural aprovada pelo autor a
  partir do plano de reforma do mesmo dia. Fundação de dados: registro
  canônico (data/canonico.json) e motor de indicadores
  (data/motor-indicadores.json) gerados por scripts/gerar_canonico.py,
  consumidos por páginas, Dashboard, relatórios e Worker, com regra de
  precedência do Censo 2022 sobre estimativas; catálogo em perfil
  DCAT-BR; frescor por fonte; matriz pública de cruzamentos. Dashboard
  como vitrine integral em três densidades. Padrão visual novo com
  símbolo % e barras de comparação. Fusões: Rio Paraíba vivo em Rios,
  Conecte sua IA em Metodologia, simulação como modo de análise de
  Mapas e incorporada às páginas temáticas (Mottas com perfil
  censitário da mancha C1). Meu bairro aposentado, com o explorador
  por bairro em Território. Menus reorganizados com critério
  declarado. Saúde e Educação com séries reais de DATASUS e INEP.
  Worker com registro canônico e bateria de perguntas de ouro.

- **v1.17 Beta (29/12/2026)**: reforma visual e de conteúdo a partir da
  reprovação do autor à v1.16. Sistema de cores por tema com identidade
  por página (body[data-tema] no CSS e no roteador). Cartão principal
  passa a exigir título que significa, frase de contexto em linguagem
  comum e gráfico: o motor de indicadores ganha os campos contexto e
  grafico, gerados por scripts/gerar_canonico.py das mesmas bases de
  cada indicador, e o Dashboard desenha um gráfico por cartão da
  vitrine. Mapas temáticos dentro das páginas: escolas municipais
  (data/geografia/escolas-municipais.geojson) na página Educação e
  equipamentos de saúde (data/geografia/equipamentos-saude.geojson)
  na página Saúde, por geocodificação declarada dos endereços oficiais
  da Prefeitura e do CNES, com precisão por ponto e falhas contadas no
  meta de cada arquivo (scripts/geocodificar_equipamentos.py e
  scripts/geocodificar_pass2.py). Séries de Saúde e Educação viram
  gráfico de linha na própria página. Rio Piagui: corrigido o vínculo
  da vazão, que a v1.16 exibia vazia quando o bloco atual do snapshot
  vinha sem vazão média, com régua de recurso ao último dia da série
  com vazão, e bloco novo da CGH Sodré (data/usina-sodre.json) com
  cadastro SIGA, SNISB e divergências declaradas. A página
  racismo.html passa a se chamar Desigualdades no título, no menu, no
  llms.txt, no manual da IA e no Worker; o arquivo e os links não
  mudam e o racismo estrutural segue como eixo analítico fundamentado
  no texto da página. Mantida a fundação da v1.16: registro canônico,
  motor, matriz de cruzamentos, carimbos e fontes.

- **v1.19 Beta (29/12/2026)**: correções dos prints do autor sobre a
  v1.18. Nasce o cartão frase (adendo na seção 10 do sistema de
  design): manchete que é uma frase com o número dentro dela,
  aplicado em História do Vale e Extração de Areia, nas páginas que
  ainda usavam rótulo + número gigante + texto miúdo; a linha do
  tempo da História sai da tabela e volta ao trilho. Educação (e
  Saúde, pelo mesmo componente): grade do mosaico sem buracos
  (spansGrade), séries em altura contida e sem a tabela duplicada
  embaixo do gráfico, série curta em barras. Rios e Represas: a
  vazão do Paraíba passa a ter apresentação única; o bloco Rio
  Paraíba vivo incorporado não repete mais a régua de risco nem o
  gráfico da vazão. Piagui reordenada e renomeada (O rio Piagui e a
  Barragem Piagui): rio medido, barragem e CGH Sodré primeiro, o
  pôlder como terra baixa protegida, e o arroz no fim, declarado
  como dado complementar. Chuva: leitura do momento e cartões
  históricos no padrão frase, com barras dos anos comparáveis e dos
  meses. Hoje: auditoria fonte a fonte dos dados diários; entram o
  cartão do Piagui (ANA 58212150), o do último aviso da Defesa Civil
  por SMS e o da lua (cálculo astronômico declarado, sem coletor na
  base), e a segunda régua do Paraíba (SIBH Rio Comprido) entra na
  leitura do cartão da vazão. Fundação v1.16 mantida: canônico,
  motor, matriz e carimbos.
- **v1.21.1 Beta (30/12/2026)**: correção de coleta, sem mudança de
  conteúdo nem de páginas além do carimbo de versão. Dois defeitos
  investigados em 30/12 (relatório de investigação do atraso da
  chuva): (1) o frescor (`data/frescor.json`) publicado na v1.21
  regrediu para 23/12 porque era gerado só na montagem local, de uma
  cópia de `data/status.json` congelada; agora ele é gerado pelos
  coletores ao fim de cada rodada, do status do próprio repositório
  (`scripts/gerar_frescor.py` + `scripts/frescor.py`, função única
  compartilhada com o `gerar_canonico.py`), e o arquivo entrou na
  lista de voláteis que nunca vão no zip
  (`scripts/conferir_publicacao.py`). A publicação da v1.21.1 leva,
  uma única vez, um frescor regenerado do status real do repositório
  para corrigir o sintoma já nesta publicação. (2) A chuva e os rios
  exibidos de manhã eram de anteontem porque só o coletor diário
  buscava a ANA e ele roda à tarde; a coleta rápida passou a buscar
  também a janela da ANA de 14 dias terminando ontem (chuva 58204000,
  Paraíba e Piagui), com a mesma função, só dias fechados, vazio nunca
  tratado como zero e merge idempotente por número de leituras. O
  coletor diário segue como rede de segurança. Declaração feita no
  frescor (cadência da ANA), em `docs/coletores.md`, no manual da IA,
  no `llms.txt` e no texto de atualização automática da página
  Metodologia e Fontes. Worker sem alteração: nenhum contexto dele
  tratava de cadência ou de frescor.
- **v1.22 Beta (30/12/2026)**: correções de leitura ditadas pelo autor
  por prints, sem coleta nova e sem mudança de método. Grade e
  espaçamento auditados em todas as páginas temáticas: seção só de
  texto (Educação e Saúde) virou texto corrido de largura cheia, fora
  de cartão e de grade; bloco de série em meia largura nunca fica
  sozinho na linha (o cartão de óbitos do SIM abria a seção com a
  outra metade vazia); títulos de seção com respiro reforçado e sem
  sobreposição ao cartão anterior. Trio de indicadores para decidir
  numa linha só (História do Vale e Extração de Areia), pela função
  única dos indicadores de decisão. Mottas: o cartão Quem vive na
  mancha C1 subiu para logo abaixo do mapa da mancha. Jardim Rony:
  lacunas declaradas como último cartão da página, regra conferida
  nas demais temáticas. Cronograma: as oito frentes em grade uniforme
  (p3, quatro por linha no desktop). Mapas temáticos: grupos de
  camadas retraídos ao abrir e só o limite municipal ligado (rios e
  estações nascem desligados). Indicadores: o motor passou de 16 para
  18 indicadores, com dois cartões novos de exposição calculados de
  bases já publicadas e registrados no canônico: pessoas em polígono
  de risco de inundação do IG (3.219 estimadas, interpolação areal) e
  pessoas em setores a até 250 m da calha do Paraíba (21.106 em 46
  setores, triagem por proximidade do centroide), fechando a linha do
  cartão da mancha C1 no catálogo. Worker sem alteração: o contexto
  dele é montado dos arquivos publicados (canônico e motor), e os
  indicadores novos entram na leitura da IA na próxima coleta do
  contexto, sem colagem nova na Cloudflare.
