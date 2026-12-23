# Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá

Plataforma web aberta de inteligência territorial e climática de Guaratinguetá, SP,
para a Prefeitura de Guaratinguetá — Secretaria de Obras e Serviços Municipais,
outros órgãos públicos e consulta cidadã. Autor: Cristoferson Vila Nova Fontes.
Licença MIT.

Site 100% estático (HTML, Bootstrap 5, Leaflet, Chart.js), sem etapa de build,
publicável direto no GitHub Pages. Os snapshots em `data/` são atualizados por
GitHub Actions às 06h, 11h e 16h (Brasília) com `scripts/atualizar_dados.py`
(Open-Meteo Forecast e avisos do INMET para o geocode 3518404, com validação
antes da gravação). A tela inicial também consulta a Open-Meteo ao vivo.

## Estado: v0.1 preliminar

- **Guaratinguetá Hoje** (`index.html`): condição atual, hora a hora, variáveis
  do dia, previsão de 7 dias e classificação operacional simples.
- **Dashboard** (`dashboard.html`): chuva medida na estação ANA 58204000,
  KPIs, mensal × normal climatológica, tabela anual e exportação CSV.
- **Mapas Temáticos** (`mapas.html`): limite municipal, setores censitários
  2022 (moradores), cursos d'água e APP, a partir de
  `data/geografia/catalogo-camadas.json`, com carregamento sob demanda.
- **Cronograma Meteorológico** (`cronograma.html`): panorama das normais
  mensais e aptidão operacional simples por serviço.
- **Alertas** (`alertas.html`): avisos INMET vigentes e histórico 2026,
  CEMADEN e contagens de SMS da Defesa Civil.
- **Rios e Represas** (`rios.html`): Paraíba e Piagui (ANA), Barragem dos
  Mottas (SIBH) e reservatórios de montante (ONS).
- **Território** (`territorio.html`): MapBiomas 1985–2025, IPVS 2022,
  população e PIB.
- **Simulação** (`simulacao.html`): triagem de população exposta por
  proximidade ao curso d'água, declarada como preliminar, não previsão.
- **Relatórios** (`relatorios.html`): boletim do dia, resumo mensal e ficha
  do município com texto do motor local, ABNT e carimbo.
- **Sobre** (`sobre.html`): fontes, metodologia e limite de responsabilidade.
- PDF preliminar via impressão do navegador (`window.print` com CSS próprio).

Dados de base em `data/clima.json`: chuva ANA mensal/anual, normais
Climate-Data.org 1991–2021, MapBiomas 1985–2025, IPVS 2022, população e PIB
(IBGE), nível/vazão do Paraíba (ANA), reservatórios do ONS e índice ONI.

## Fases seguintes

1. PDF técnico com jsPDF (modal de metadados, referências ABNT, carimbo).
2. Dashboard com filtros por período, comparação histórica 10/20/30 anos e
   deep linking.
3. Novas camadas: suscetibilidade IPT/CPRM, IPVS por setor, ottobacias,
   bairros e vias; cenários climáticos sobre o mapa.
4. Cronograma com janelas de obra personalizadas sobre a série medida.
5. Motor de texto técnico local e camada opcional de IA com chave do usuário.
6. Auditoria de segurança e acessibilidade para a v1.0.

Dados meteorológicos: Open-Meteo (CC BY 4.0). Chuva oficial: ANA e CEMADEN.
Este observatório é subsídio técnico ao planejamento e não substitui alertas
oficiais da Defesa Civil e do CEMADEN.
