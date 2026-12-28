# Histórico de versões e decisões

Autor: Cristoferson Vila Nova Fontes. Licença MIT.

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

Decisões estruturantes registradas: site estático mantido (ver
[arquitetura.md](arquitetura.md)); histórico canônico versionado no
repositório; dado sem leitura nunca é zero; modelo sempre rotulado; estudo
separado de dado oficial; lacuna declarada com rota, nunca inventada.

- **v1.5 Beta (28/12/2026)** — correção integral da auditoria interna de
  28/12/2026 (47 achados): vigência de avisos INMET calculada no navegador,
  faixa de defasagem, trava de monotonicidade nos coletores, limiares únicos,
  limpeza de dados, acessibilidade, performance e fontes novas (Siconfi,
  BCB/IPCA, IBGE). Zip de publicação nunca leva `data/` volátil.
