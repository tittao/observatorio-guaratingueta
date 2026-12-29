# Indicadores municipais e cruzamentos (v1.15.1 Beta)

Versão documentada: **v1.15.1 Beta, 29/12/2026**. A base de indicadores entrou na
v1.2 Beta (capturas com proveniência de 24/12/2026); a v1.8 (frente A) não muda
número nem fórmula — registra neste documento a metodologia do semáforo
condicional da leitura cruzada e as limitações abaixo, para a regra não viver
só na tela/`app.js`.

Snapshot: `data/indicadores.json`, gerado por `scripts/gerar_indicadores.py`
das capturas com proveniência de 24/12/2026. Página: `indicadores.html`.
Relatório: "Relatório de indicadores municipais" na Central de Relatórios.

## O que entrou, com números da captura

- **Educação**: 42 escolas municipais listadas (Prefeitura) e IDEB da rede
  municipal 2021/2023/2025. Estaduais/privadas, matrículas e coordenadas:
  lacuna INEP com rota (microdados do Censo Escolar).
- **Saúde**: 43 unidades listadas com código CNES na página da Prefeitura
  (15 UBS, 17 ESF). Leitos, mortalidade infantil e cobertura APS: lacuna
  DataSUS/CNES com rota.
- **Assistência**: 15 equipamentos SUAS (4 CRAS, 1 CREAS) do Censo SUAS 2025,
  com coordenada — cruzados com a camada de risco de inundação do IG
  (ponto em polígono): 0 dentro, 13 fora, 2 sem coordenada.
- **Segurança**: série anual SSP-SP 2001–2025 e taxas por 100 mil; sem
  recorte público por bairro.
- **Emprego/economia**: PIB IBGE 2018–2023 (nominal), CEMPRE, população;
  emprego por bairro não é público.
- **Censo 2022**: 251 setores, 118.044 moradores, 39 bairros IBGE com
  população e domicílios.
- **Infraestrutura (OSM, piso colaborativo)**: 1.468,5 km de vias mapeadas,
  410,5 km asphalt, 288,2 km unpaved, 42,9% sem marcação de superfície;
  26 pontos de ônibus e 2 postes mapeados — submapeamento declarado.
- **Lixo/esgoto (SAEG/SINISA)**: coleta domiciliar 100% declarada; esgoto com
  coleta alta e tratamento bem abaixo, definições diferentes por fonte/ano
  declaradas, sem comparação indevida.
- **Ambiente**: 273,3 km de cursos d'água OSM, 0 nascentes mapeadas;
  GBIF 33.832 ocorrências e 1.073 espécies (esforço, não abundância).
- **Alagamentos históricos**: Atlas 2006–2024 + PLANCON fev/2024 + episódios
  oficiais de 2026, com chuva ANA do dia quando a série alcança.
- **Estudos**: 47 estudos verificáveis (principalmente UNESP/FEG), página própria
  `estudos.html` com busca/filtro, cruzamento estudo × dado atual e citação ABNT.
- **Lacunas**: 35 declaradas com rota (zoneamento sem vetor, loteamentos sem
  lista, raios sem valor municipal, ilha de calor sem mapa por bairro etc.).

## Cruzamentos centrais e seus limites

1. **Equipamento público x risco** — feito onde há coordenada (SUAS).
   Escola e saúde sem coordenada oficial: cruzamento declarado como lacuna,
   sem geocodificação no chute.
2. **Infraestrutura x vulnerabilidade** — parcial: IPVS agregado e Censo por
   bairro/setor existem; IPVS por setor e inventários oficiais de ônibus,
   iluminação e pavimentação não são públicos.
3. **Zoneamento x APA/APP/risco** — camadas de UC/APP/risco existem nos
   Mapas; o zoneamento vetorial não é público, então a pergunta "posso
   construir aqui?" segue exigindo Prefeitura/ICMBio.
4. **Alagamento histórico x chuva medida** — feito evento a evento desde
   dez/2018; antes disso, ausência de estação declarada.
5. **Calor x arborização x saúde** — não fechado: temperatura é ERA5
   (modelo, grade larga), dossel urbano não obtido e saúde sem coordenada.
   Método Landsat registrado como rota, sem mapa inventado.

## Motor único de decisão operacional (Hoje, Cronograma e Boletim)

Semáforo, frentes de trabalho e aptidão do Boletim não são três regras:
são três leituras da mesma função, `decisaoOperacional(ctx)` em
`assets/js/app.js`, com limiares declarados em `LIMIARES_OPERACIONAIS`
e parâmetros por frente em `FRENTES_OPERACIONAIS` (gatilhos, vento de
adiamento da altura, temperatura mínima da pavimentação). Mudar um
limiar muda as três páginas juntas. Cor é nível de atenção pela regra,
não certeza de evento; cada tela declara a regra em linguagem comum.

- **Chuva forte 48 h** (dia escolhido + dia seguinte previstos):
  < 10 mm verde; 10–<30 amarelo; 30–<60 laranja; ≥ 60 vermelho.
  Reserva sem mm: condição descrita com chuva/tempestade/pancada parte
  de amarelo.
- **Alagamento/enxurrada**: parte do nível da chuva e só eleva com solo
  saturado (ANA > 300 mm em 30 dias **ou** > 150 mm em 15 dias) e/ou
  CEMADEN ≥ 30 mm em 72 h **se houver chuva prevista relevante**
  (chuva48 ≥ 10 mm ou intensidade horária máxima ≥ 10 mm/h). Em dia
  seco, saturação passada não eleva o nível. Suscetibilidade IPT/CPRM
  é contexto de onde olhar, não previsão de mancha.
- **Rio Paraíba**: percentil de nível/vazão na série desde 2018
  (< 75 verde; 75–<90 amarelo; 90–<97 laranja; ≥ 97 vermelho).
  **Mottas não entra na cor**: distância bruta ao extravasamento da
  telemetria e taxa de elevação vão no texto, sem classe por metro fixo
  enquanto o datum divergir do PSB. Percentil não é cota de inundação
  nem de alerta oficial. Solo/CEMADEN/rio medidos hoje só valem para
  hoje e amanhã; de D+2 em diante o rio não é projetado (ícone cinza).
- **Calor**: maior máxima prevista em 48 h (< 32 °C verde; 32–<35
  amarelo; 35–<38 laranja; ≥ 38 vermelho). Nas frentes, a mesma régua
  vale para a máxima do dia, como triagem — não substitui o IBUTG da
  NR-15, Anexo 3.
- **Piso por aviso**: aviso INMET na janela eleva o tema no mínimo à
  severidade do aviso (Perigo Potencial = amarelo; Perigo = laranja;
  Grande Perigo = vermelho), em todas as páginas: para as frentes,
  aviso de chuva torna a chuva "provável" (≥ Perigo Potencial) ou
  "forte" (≥ Perigo) mesmo com mm previsto baixo. Vendaval/granizo
  fora do tema chuva. Aviso é alerta emitido, não evento.
- **Frentes do Cronograma**: chuva provável = ≥ 2 mm previstos, ou
  probabilidade ≥ 60%, ou piso de aviso; chuva forte = ≥ 10 mm, ou
  aviso ≥ Perigo; solo saturado pela régua única acima (antes o
  Cronograma só olhava 30 dias — regra contraditória eliminada).
- **Aptidão do Boletim**: não decide mais só pelo acumulado de 72 h.
  Restrita com aviso de Perigo/Grande Perigo, ou ≥ 50 mm medidos em
  72 h, ou ≥ 25 mm em 72 h sobre solo saturado/CEMADEN ≥ 30 mm/72 h;
  condicionada com ≥ 25 mm em 72 h, qualquer aviso vigente, solo
  saturado ou CEMADEN ≥ 30 mm/72 h; sem acumulado medido, não libera
  no escuro. Os motivos vão escritos no boletim.
- **Degradação declarada**: sem Open-Meteo, usa-se a reserva
  CPTEC/INPE + INMET, sem mm previstos — a chuva parte da condição
  descrita e a confiança cai para baixa. Sem previsão de hoje, os
  semáforos de 48 h não são calculados a partir de reserva antiga.

## Validação das regras e QC (interface)

A página Metodologia carrega `data/validacao.json` (opcional) e mostra,
em linguagem comum primeiro: hindcast (regra testada no passado),
modelos comparados, correlação entre estações, QC com antes/depois e
sensibilidade dos limiares a ±15%, com POD/FAR/CSI explicados e
limitações declaradas. A página Chuva mostra o card de QC
antes/depois (sequência seca, climatologia) e os trechos suspeitos de
`validacao.json` e/ou do campo de qualidade de `chuva.json`
(`qualidade.suspeito/suspeitos`). Divergência grande entre estações
não prova chuva localizada: a estação divergente é tratada primeiro
como suspeita.

O leitor de `validacao.json` é defensivo quanto ao schema. Schema
publicado: `meta` (com `limitacoes`), `hindcast_semaforo` (matriz de
confusão do nível ≥ 2, frequência por cor, `sensibilidade_limiares`
−15%/base/+15%), `era5_x_ana` (diário/mensal/categórico),
`openmeteo_x_ana` (status dos pares previsão×observado),
`defluencia_x_vazao` (`por_defasagem`, bruta e pré-branqueada), `qc`
(`periodos_suspeitos_razao_mensal`, `sequencias_secas_longas`,
`impactos_antes_depois` com sequência seca e climatologia) e
`conclusoes`. Também aceita os formatos genéricos `hindcast`,
`modelos`, `correlacao`, `qc.antes`/`qc.depois` e `sensibilidade`;
métrica como fração 0–1 ou percentual; chaves em português ou inglês.
Arquivo ausente ou parte faltante degrada para "ainda não publicado",
sem faixa de erro e sem número inventado.

## Limitações (frente A, v1.8)

- **Sem índice de vulnerabilidade composto próprio**: não há número único
  publicado; há IPVS/SEADE 2022 agregado e cruzamentos declarados parciais
  (acima). Qualquer contador composto exibido deve mostrar fórmula/pesos na
  própria tela; sem isso, não reutilizar como índice.
- **Sem leitura não é zero** (ANA 58204000 com falhas longas em 2021/2022,
  anos não comparáveis como completos); quebra de série declarada no texto
  ainda merece marca visual no gráfico (fila aberta, fora da frente A).
- **Medição x modelo**: chuva oficial é medida (ANA/CEMADEN); ERA5/Open-Meteo
  e normais são modelo rotulado, inclusive no semáforo (previsão, não
  medição).
- **Alertas**: não há feed oficial da Defesa Civil municipal integrado;
  INMET/CEMADEN são as fontes vigentes. Emergências: 199/193.
- **Conteúdo dinâmico**: valores e semáforos são montados no navegador a
  partir de `data/*.json`; a casca HTML traz só o resumo estático
  (`<noscript>`, meta description/Open Graph, gerados por
  `scripts/gerar_paginas.py`). Para auditar número, use os dados brutos e
  confira `data/status.json`/`data/fontes-registro.json` (idade do dado).
- Âncoras estáveis: `metodologia.html#limitacoes`, `#como-citar` e
  `#governanca`.
