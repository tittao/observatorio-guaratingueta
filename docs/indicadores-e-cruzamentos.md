# Indicadores municipais e cruzamentos (v1.2 Beta)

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
- **Estudos**: 24 estudos verificáveis (14 UNESP incl. FEG), rotulados como
  estudo, com citação ABNT.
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
