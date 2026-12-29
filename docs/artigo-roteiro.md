# Roteiro de artigo — recorte hidrometeorológico e governança de dados abertos

Versão documentada: **v1.15.1 Beta, 29/12/2026** (resultados da validação da
**v1.9 Beta**, `data/validacao.json` gerado em 28/12/2026). Autor do
Observatório: Cristoferson Vila Nova Fontes. Este roteiro é material de
trabalho para escrever o artigo — não é o artigo. Complementa
[`trabalho-academico.md`](trabalho-academico.md) (estrutura geral) com o
recorte, as perguntas, os métodos e os números já calculados.

## Recorte

Um município médio do Vale do Paraíba (Guaratinguetá, SP) com histórico de
cheias, dado público abundante mas fragmentado entre órgãos federais,
estaduais e municipais, e uma ferramenta municipal de código aberto que
integra, cruza e **valida** esse dado para decisão operacional (Secretaria de
Obras, Defesa Civil, consulta cidadã). O artigo não é "apresentação do site":
é o estudo de caso de como regras simples de alerta se comportam quando
testadas contra 8 anos de observação — e do que a governança do dado
(proveniência, qualidade, lacuna declarada, correção pública) muda na
confiabilidade do número que chega ao gestor.

Títulos candidatos (escolher um, ajustar ao periódico):

1. "Do dado espalhado à decisão: validação de semáforos de alagamento e
   governança de dados abertos num observatório municipal (Guaratinguetá, SP)"
2. "Hindcast 2019–2026 de limiares de chuva para alagamento urbano e controle
   de qualidade pluviométrico em rede municipal de baixo custo"
3. "Observatório municipal de código aberto como instrumento de gestão
   hidrometeorológica: métodos, validação e limites"

## Perguntas de pesquisa

1. Limiares simples de chuva acumulada (48 h), com bônus de solo saturado e de
   pluviômetros locais, separam dias com e sem evento registrado de
   alagamento/desastre em Guaratinguetá? Com que frequência de alerta?
2. Quanto do "recorde climático" publicado por uma série municipal é, na
   verdade, falha de estação? Um controle de qualidade (QC) automatizado e
   auditável muda as estatísticas que o gestor lê?
3. Modelo de reanálise (ERA5) e previsão aberta (Open-Meteo) servem para quê,
   exatamente, num município sem rede própria densa — contexto, QC, gatilho?
4. A operação de reservatórios a montante (defluência Santa Branca + Jaguari)
   antecipa a vazão do Paraíba no município em escala diária, ou é só base?
5. (Governança) Que práticas mínimas — proveniência por número, ausência
   nunca zero, modelo rotulado, lacuna com rota, canal público de correção,
   validação publicada com limitações — tornam um observatório municipal
   auditável por terceiros e por agentes de IA, sem custo de plataforma?

## Métodos (o que já está implementado e documentado)

- **Fontes e captura com proveniência**: coletores autônomos (horários,
  diários, mensais) sobre ANA (chuva 58204000 desde 06/12/2018; nível/vazão do
  Paraíba; Piagui), CEMADEN (3 pluviômetros, 6.803 dias-estação), INMET
  (avisos), ONS (reservatórios, série 01/01/2015–22/12/2026), SP Águas/SIBH,
  Open-Meteo/ERA5 (modelo rotulado) e capturas estáticas oficiais. Inventário
  vivo em `data/fontes-registro.json`; regras de qualidade em
  [`dados-e-fontes.md`](dados-e-fontes.md) (sem leitura é `null`, nunca zero;
  modelo sempre rotulado; lacuna declarada com rota).
- **QC pluviométrico automatizado** (`scripts/coletores/qc.py`): sequência de
  zeros >30 dias em estação chuvosa divergente das vizinhas; gotejamento
  >10 dias entre 0,2–3,0 mm/dia; desvio mensal >50% contra a mediana das
  vizinhas (com trava de coerência); lista fixa auditada de períodos
  suspeitos (ANA set–nov/2019; Santa Luzia dez/2021–10/03/2022; São Benedito
  fev/2024 e nov/2026; Esperança 2026). Período suspeito é marcado
  (`qualidade: 'suspeito'`, com motivos), o bruto é preservado e o período sai
  de sequência seca/chuvosa, climatologia, extremos, janelas e distribuição —
  nunca é "corrigido" por estimativa.
- **Hindcast do semáforo de alagamento** (`scripts/validacao.py` →
  `data/validacao.json`): para cada dia D de 2019–2026, chuva48 = ANA
  observada de D + D+1 como **proxy declarada** da previsão de 48 h; solo30/
  solo15 e CEMADEN72 estritamente antecedentes (terminam em D−1); cobertura
  mínima de solo 27/30 e 13/15 dias; CEMADEN72 = maior estação com 3/3 dias.
  Limiares chuva48 de 10/30/60 mm; bônus +1 se solo30 >300 mm ou solo15
  >150 mm; bônus +1 se maior CEMADEN ≥30 mm/72 h; bônus só com chuva48
  ≥10 mm (condição v1.8). Evento observado conta se cai na janela [D, D+1].
  Métricas: distribuição por cor, matriz de confusão no nível ≥2 (laranja ou
  mais), POD, FAR, CSI com IC95 de Wilson, e sensibilidade ±15% nos limiares.
- **Modelo × estação**: ERA5 diário/mensal pareado com ANA (viés, MAE, RMSE,
  correlação; mensal com ≥25 dias pareados e somas nos mesmos dias);
  Open-Meteo × ANA só com pares de lead ≥0 e métricas apenas com n ≥30.
- **Montante × rio**: defluência (Santa Branca + Jaguari, ONS; Paraibuna passa
  por Santa Branca) × vazão média ANA, defasagens 0–7 dias, correlação bruta
  e **pré-branqueada AR1** (ajustada na defluência, aplicada às duas séries),
  estratos com/sem vertimento, IC95 de Fisher em todas as células.
- **Motor único de decisão**: `decisaoOperacional(ctx)` com limiares e frentes
  compartilhados pelas telas Hoje, Cronograma e Boletim — a mesma regra que o
  hindcast valida é a que a interface aplica (sem divergência tela × método).
- **Governança**: arquitetura estática + JSON públicos + Worker de IA com
  fonte citada; canal público de correção; versão e data em cada página;
  citação ABNT por página; `CITATION.cff` e `DATA_LICENSE.md` separando MIT
  (código) de licenças dos dados por fonte; pacote congelado reproduzível
  ([`reprodutibilidade.md`](reprodutibilidade.md)).

## Resultados já calculados (v1.9 Beta — usar estes números, com a fonte)

Todos de `data/validacao.json` (gerado em 28/12/2026 por
`scripts/validacao.py` sobre o histórico canônico versionado) e do relatório
da frente B de validação da v1.9. Ao escrever, citar versão e data; se a
validação for rerodada, atualizar a tabela inteira, nunca um número solto.

### Hindcast do semáforo (2019–2026)

- Período 02/01/2019–21/12/2026: **2.653 dias avaliáveis** de 2.912 dias de
  calendário; 259 excluídos sem cobertura (lacuna ANA 21/11/2021–03/04/2022 e
  entorno); 2.312 dias com CEMADEN72.
- Distribuição do semáforo de alagamento: verde 76,97% (2.042 dias), amarelo
  10,74% (285), laranja 7,54% (200), vermelho 4,75% (126); **laranja ou mais
  em 12,29% dos dias (326 dias)** — a frequência de alerta é o número
  acionável para dimensionar plantão e cronograma.
- Eventos datados na matriz: só **4** (1 dos 13 registros do Atlas Digital de
  Desastres é avaliável na série ANA — 22/02/2024, chuvas intensas; os demais
  são de 2006–2013, anteriores à estação — mais 3 episódios oficiais de
  2026), gerando 8 janelas, todas em laranja ou mais. Tamandaré fev/2024
  (mês de 340,4 mm na ANA, maior dia 21/02 com 120,8 mm, 11 dias em laranja ou
  mais no mês) entra como leitura do mês, fora da matriz, por não ter dia
  exato e poder ser o mesmo episódio do Atlas.
- Matriz nível ≥2: TP 8, FP 318, FN 0, TN 2.327; **POD 1,00 (IC95
  0,676–1,00), FAR 0,975, CSI 0,025**. Leitura honesta obrigatória no artigo:
  POD é teto otimista (chuva observada como proxy da previsão) e FAR é teto
  pessimista (registro de eventos incompleto e enviesado para desastres
  grandes); com n = 4 eventos, os limiares **não são refutados nem
  calibrados** — o que o hindcast entrega é a frequência de alerta e a
  ausência de evento registrado fora do alerta.
- Sensibilidade ±15% nos limiares: laranja ou mais vai a 15,95% (−15%) ou
  9,62% (+15%), POD segue 1,0. A condição v1.8 (bônus só com chuva48 ≥10 mm)
  impede 57 dias secos de pintar laranja.

### QC pluviométrico — antes/depois

- Sequência seca recorde publicada: **81 dias (05/09–24/11/2019) → 35 dias
  (23/06–27/07/2021)** após excluir o subregistro ANA de set–nov/2019 — o
  "recorde" era falha de estação, não clima.
- Climatologia (mediana mensal): setembro 30,2 → 34,6 mm; outubro 154,5 →
  192,0 mm; novembro 160,2 → 178,9 mm. Recordes de janela e extremos,
  inalterados.
- QC sinalizou 11 períodos suspeitos por razão mensal, 2 sequências secas
  suspeitas e 5 lacunas ≥15 dias no conjunto avaliado.

### Modelo × estação

- **ERA5 × ANA** diário (n = 2.785 pares): viés −0,839 mm/dia (−23,4%), MAE
  3,17 mm, RMSE 7,85 mm, r = 0,509; mensal (n = 90 meses): viés −25,3 mm/mês,
  r = 0,862. Perde extremos: em dias com ANA >50 mm, o modelo marca em média
  13,1 mm. Conclusão do artigo: reanálise serve para contexto, temperatura e
  referência de QC — não substitui estação para gatilho de alerta.
- **Open-Meteo × ANA**: **insuficiente — 0 pares válidos** com lead ≥0 até a
  v1.9; ainda não dá para medir o acerto da previsão que alimenta o semáforo.
  O bloco calcula sozinho quando n ≥30. Declarar como resultado negativo/
  lacuna, não omitir.

### Montante × Paraíba

- Correlação bruta máxima defluência × vazão: r = 0,293 (defasagem de 4 dias);
  **pré-branqueada AR1: máxima 0,155 (3 dias)**, ~0 nas demais defasagens —
  trânsito real de 2–3 dias, o resto é autocorrelação das séries. Com
  vertimento a montante, r menor (0,146–0,188) que sem vertimento
  (0,252–0,287). Leitura: montante é base do rio, não gatilho diário de
  alerta no município.

## Figuras e tabelas propostas

1. Mapa do município com estações (ANA 58204000/58212150, CEMADEN, Mottas
   2D-067) e bacia do Paraíba — gerável das camadas do próprio Observatório,
   com atribuição OSM/ODbL e fontes.
2. Fluxograma do pipeline: fonte → coletor → histórico canônico → QC →
   snapshot → semáforo/motor único → telas e IA, com o ponto onde a
   proveniência é gravada.
3. Tabela do hindcast: distribuição por cor, matriz de confusão, POD/FAR/CSI
   com IC e a leitura de tetos (otimista/pessimista) em nota.
4. Gráfico antes/depois do QC: sequência seca recorde e medianas mensais
   set–nov com e sem períodos suspeitos.
5. Dispersão ERA5 × ANA (diário e mensal) com viés/MAE/r; destaque dos dias
   ANA >50 mm.
6. Correlograma defluência × vazão bruto × pré-branqueado (0–7 dias, com IC).
7. Quadro de governança: prática adotada × problema que resolve × onde
   verificar no repositório (arquivo/página).

## Limitações (declarar no artigo, sem suavizar)

- **Proxy perfeita no hindcast**: a chuva48 é a observada; o POD real com
  previsão Open-Meteo será menor. O hindcast valida limiares, não a previsão —
  e a previsão ainda não tem pares suficientes para validação (0 pares).
- **Registro de eventos incompleto e enviesado**: 12 dos 13 Atlas são
  anteriores à série ANA (2006–2013); só 4 eventos datados caem em 2019–2026.
  FAR/CSI são tetos pessimistas, POD tem IC largo; ausência de registro não é
  ausência de alagamento (alagamento sem decretação não entra no Atlas).
- Intensidade horária (≥10 mm/h) e piso de aviso INMET do aplicativo não
  entram no hindcast (sem série diária equivalente): a regra validada é a de
  limiares de chuva/solo/CEMADEN, não a tela inteira.
- CEMADEN diário só existe de dez/2019 (São Benedito de nov/2020) a nov/2026:
  em 2019 e em dez/2026 o bônus CEMADEN nunca dispara.
- Séries com subregistro sinalizado contaminam solo, CEMADEN72 e
  climatologia; variantes sem os suspeitos acompanham cada bloco da validação.
- ERA5 é reanálise em grade, não estação pontual: parte do erro diário é
  representatividade espacial.
- Correlação defluência × vazão é associação, não causalidade operacional; o
  IC de Fisher ignora autocorrelação (daí a versão pré-branqueada).
- Estudo de caso único, sem grupo de controle: a replicabilidade para outros
  municípios é argumentada pela arquitetura e pelo custo, não demonstrada.
- Sem dados pessoais: o trabalho usa só dados públicos agregados/ambientais;
  declarar isso na seção de ética conforme a norma do periódico.

## Discussão — fios condutores

- Frequência de alerta (12,29% em laranja ou mais) como variável de gestão:
  é ela que dimensiona plantão, cronograma de obras e comunicação, mesmo
  quando POD/FAR não são estimáveis com o registro disponível.
- QC como política pública de dado: sem ele, o município publicaria um
  "recorde de seca" de 81 dias que era falha de estação; com ele, o número
  cai para 35 dias e a climatologia de primavera sobe — decisão de
  abastecimento e de obra muda.
- Modelo aberto tem papel delimitado: contexto e QC, não gatilho; e a
  previsão que alimenta o alerta precisa de arquivo próprio de pares
  previsão × observado para um dia ser validável (lição de governança:
  coletar a previsão emitida, não só o observado).
- Montante como base, chuva local como gatilho: implicação direta para onde
  investir em monitoramento (pluviômetro local e solo) versus acompanhar
  defluência.
- Governança mínima replicável: proveniência por número, ausência ≠ zero,
  modelo rotulado, lacuna com rota, correção pública, validação com
  limitações na própria tela, código MIT e dados com licença por fonte —
  custo de plataforma próximo de zero (site estático + JSON públicos).

## Periódicos e eventos candidatos (conferir normas antes de submeter)

Lista de **candidatos plausíveis** pelo tema — escopo, formato, taxas,
periodicidade e classificação vigente **não foram verificados aqui** e devem
ser conferidos nas normas de cada periódico na data da submissão. Não afirmar
escopo nem Qualis no manuscrito sem essa conferência.

- **Recursos hídricos / hidrologia**: Revista Brasileira de Recursos Hídricos
  (RBRH, ABRHidro); REGA — Revista de Gestão de Água da América Latina.
- **Meteorologia / clima**: Revista Brasileira de Meteorologia (Sociedade
  Brasileira de Meteorologia).
- **Gestão urbana / território**: urbe — Revista Brasileira de Gestão Urbana;
  Cadernos Metrópole; Ambiente & Sociedade.
- **Administração pública / dados abertos**: Revista de Administração Pública
  (RAP); Informação & Sociedade: Estudos; Transinformação (ciência da
  informação e dados).
- **Geografia / cartografia**: Revista Brasileira de Geografia (IBGE);
  Mercator; Geousp; Revista Brasileira de Cartografia.
- **Eventos (versão curta / relato)**: Simpósio Brasileiro de Recursos
  Hídricos (ABRHidro); Congresso Brasileiro de Meteorologia; congressos de
  gestão pública e de dados abertos — conferir edital, eixo temático e prazo
  de cada edição.

Estratégia sugerida: um artigo completo no recorte hidrometeorológico
(perguntas 1–4, com a governança como seção de método/discussão) e, se houver
fôlego, um segundo texto curto de relato de experiência em governança de
dados (pergunta 5). Não submeter o mesmo manuscrito a dois periódicos ao
mesmo tempo.

## Checklist antes de escrever/submeter

- [ ] Congelar a versão citada (tag/pacote com hashes — ver
      [`reprodutibilidade.md`](reprodutibilidade.md)) e, se possível, DOI da
      versão; citar o software pelo `CITATION.cff`.
- [ ] Rerodar `scripts/validacao.py` no pacote congelado e conferir se os
      números batem com a tabela acima; divergência = atualizar o roteiro.
- [ ] Decidir autoria/coautoria e afiliação a declarar; registrar ORCID do
      autor se ele criar um (não inventar identificador).
- [ ] Conferir escopo, normas, modelo de manuscrito e política de dados do
      periódico escolhido; adaptar título/resumo ao formato exigido.
- [ ] Revisar atribuições de figuras/dados conforme
      [`DATA_LICENSE.md`](../DATA_LICENSE.md) (OSM ODbL, Open-Meteo CC BY 4.0,
      ERA5/Copernicus, órgãos oficiais).
- [ ] Declarar financiamento/ausência dele, conflito de interesses e uso de
      IA na redação conforme a norma do periódico, se exigido.
