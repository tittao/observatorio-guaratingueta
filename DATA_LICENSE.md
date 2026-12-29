# Licenças: código × dados

Versão documentada: **v1.15 Beta, 29/12/2026**. Autor do software:
Cristoferson Vila Nova Fontes.

Este repositório mistura duas coisas com regimes diferentes. Não confunda:

1. **Código e textos próprios** (HTML/CSS/JS, scripts Python, documentação
   escrita para o Observatório, indicadores e cruzamentos derivados):
   **licença MIT**, texto integral em [`LICENSE`](LICENSE). Pode usar, copiar,
   modificar e redistribuir, mantendo o aviso de copyright e a licença.
2. **Dados de terceiros** (séries, camadas, estatísticas e documentos
   capturados de órgãos e serviços): **não são relicenciados pela MIT**. Cada
   fonte mantém os termos da origem. Este arquivo registra, fonte a fonte, o
   que se sabe da licença, a atribuição devida e a cautela onde a licença
   formal **não foi confirmada** neste repositório.

Regra geral de reutilização: cite a fonte original (órgão, conjunto, período e
data de acesso), não só o Observatório; confira os termos vigentes na origem
antes de redistribuir em massa ou usar comercialmente; e não presuma licença
Creative Commons onde ela não estiver escrita na fonte. O fato de um dado ser
público e acessível (Lei de Acesso à Informação, políticas de dados abertos)
não equivale automaticamente a uma licença aberta formal de reutilização —
na dúvida, vale o termo da fonte.

O inventário vivo das fontes (órgão, o que fornece, frequência e última
atualização) é `data/fontes-registro.json`, exibido na página Metodologia e
Fontes. Este documento trata só da parte jurídica/atribuição.

## Fontes com licença conhecida

| Fonte | O que entra | Licença / termos | Atribuição |
|---|---|---|---|
| OpenStreetMap | Base cartográfica, malha viária/pavimentação, pontos, hidrografia colaborativa | **ODbL 1.0** (Open Database License). Bases derivadas redistribuídas devem manter ODbL e atribuição; ver openstreetmap.org/copyright | "© OpenStreetMap contributors" |
| Open-Meteo | Previsão horária de 7 dias (modelo, rotulado) e acesso à reanálise | **CC BY 4.0** nos termos do serviço, com atribuição e link; conferir limites de uso da API gratuita nos termos vigentes | "Dados de previsão: Open-Meteo (CC BY 4.0)" |
| ERA5 (ECMWF) via Copernicus/Open-Meteo | Temperatura e chuva modeladas 2018–hoje (reanálise, rotulada como modelo) | **Licença Copernicus/ECMWF** de uso dos dados, com atribuição obrigatória à fonte e aviso de que o ECMWF/Copernicus não endossa o uso; não é CC. Conferir os termos vigentes do Copernicus Climate Change Service | "Dados ERA5: Copernicus Climate Change Service / ECMWF", com a declaração de atribuição exigida pelos termos |
| Esri (imagem de satélite) | Camada de imagem nos mapas, carregada ao vivo no navegador | **Termos de uso Esri/ArcGIS**: exibição em mapa com atribuição; **não** baixar, extrair nem redistribuir os tiles/imagens como dado próprio | Atribuição exibida no mapa (Esri e provedores da imagem) |
| climate-data.org | Normais climatológicas modeladas 1991–2021, só como referência de percentual | Termos próprios do site; **licença de redistribuição não confirmada**. Uso aqui é referencial (percentual do normal), sempre rotulado como modelo | "Normais modeladas: climate-data.org" |

## Fontes públicas oficiais — licença formal não confirmada

Para as fontes abaixo, os dados são públicos e obtidos de canais oficiais
(portais, APIs e arquivos abertos dos órgãos), mas **este repositório não
confirmou uma licença formal de reutilização** (CC BY, ODbL ou equivalente)
para cada conjunto. Tratamento adotado: uso com **atribuição integral à
fonte**, sem relicenciar, sem revender o dado bruto como próprio e com
recomendação expressa de conferir os termos/portal de dados abertos do órgão
antes de redistribuir. Se algum órgão publicar licença formal, este arquivo
deve ser atualizado com o link.

| Fonte | O que entra | Cautela |
|---|---|---|
| ANA / SNIRH | Chuva (estações 58204000 e 58212150), nível e vazão do Paraíba, nível do Piagui; ottobacias e inventário de estações | Atribuir "ANA — Agência Nacional de Águas e Saneamento Básico" com estação e período. Série oficial de chuva do Observatório; ausência de leitura é `null`, nunca zero |
| CEMADEN | Alertas de desastre e chuva acumulada/diária derivada de 3 pluviômetros | Atribuir "CEMADEN/MCTI". Chuva diária é derivada dos acumulados horários — declarar a derivação ao reutilizar |
| INMET (e CPTEC/INPE) | Avisos meteorológicos, previsão municipal | Atribuir "INMET" / "CPTEC/INPE" com data/hora de emissão. Aviso é produto operacional: não republicar como se vigente após o vencimento |
| ONS | Volume útil e defluência de Paraibuna, Santa Branca, Jaguari e Funil | Atribuir "ONS — Operador Nacional do Sistema Elétrico". Dado operacional do sistema elétrico; conferir termos do portal de dados abertos do ONS |
| CETESB | Qualidade do ar (boletim regional); IQA/IAP na captação 2018–2023 | Atribuir "CETESB/SP" com ponto e período. Índice tem método próprio da CETESB — não recalcular sem declarar |
| INPE | Focos de calor (BDQueimadas), PRODES/DETER, SISAM, CPTEC | Atribuir "INPE" e o produto específico. DETER consta como lacuna estrutural, não como zero |
| IBGE | Censo 2022 (setores, FCU), PIB, CEMPRE, PAM | Atribuir "IBGE" com pesquisa, ano e tabela. Respeitar notas metodológicas e sigilo estatístico das divulgações |
| Siconfi / Tesouro Nacional | Finanças municipais (receitas, despesas, relatórios fiscais) | Atribuir "Siconfi — Tesouro Nacional / Ministério da Fazenda", exercício e período. Valor declarado pelo ente; divergência é do declarante, não corrigir em silêncio |
| Banco Central do Brasil (BCB) | Séries econômicas (ex.: IPCA via SGS) | Atribuir "Banco Central do Brasil", código da série e data de acesso |
| SAEG | Qualidade da água distribuída (relatórios mensais), Carta de Serviços | Atribuir "SAEG Guaratinguetá". Autarquia municipal; relatório é documento oficial do prestador |
| SP Águas / SIBH (ex-DAEE) | Cota da Barragem dos Mottas (2D-067), Rio Comprido (2D-006), pluviômetro D2-088; pôlder do Jardim Rony | Atribuir "SP Águas/SIBH" com código da estação. Cota tem datum próprio — declarar divergência de datum ao reutilizar |
| SNISB / ANA | Inventário de barragens cadastradas (uso, CRI, DPA, completude) | Atribuir "SNISB/ANA". Cadastro declaratório: completude e classificação são as do sistema, não vistoria do Observatório |
| SINISA (Ministério das Cidades) | Água, esgoto, coleta, tratamento, perdas, resíduos | Atribuir "SINISA — Ministério das Cidades" com ano de referência. Dado declarado pelo prestador/município |
| IBGE, Censos e SIDRA | Cor ou raça 2010 e 2022 (tabela 9605), religião (amostra), setores | Atribuir "IBGE" com censo, tabela e recorte. Autodeclaração não é ancestralidade |
| Recenseamento de 1872 via literatura | Livres e escravizados de Guaratinguetá em 1872 | Citar o volume e a síntese acadêmica (Marcondes e Motta, 2001). Condição jurídica de época |
| SP Águas, Hub de Segurança Hídrica | Diagrama da bacia e reservatórios, leitura sobre base ONS | Dado público sem licença expressa na página; citar a fonte e a data de acesso |
| ANA SAR e SIGA CEIVAP/AGEVAP | Boletim diário de reservatórios; pontos de controle da bacia | Dados abertos da ANA; licença do portal CEIVAP não declarada, citar a fonte |
| ANEEL SIGA | Cadastro de empreendimentos de geração | Dados abertos da ANEEL |
| SGB com IPT | Cartas de suscetibilidade municipais | Dado público do SGB; suscetibilidade não é mancha de inundação |
| AdaptaBrasil MCTI/INPE | Índices municipais de risco e estresse hídrico | Dados abertos; índice modelado, não medição local |
| Sisagua, Ministério da Saúde | Qualidade da água tratada por município | Dados abertos; controle do prestador e vigilância são séries distintas |
| S2iD, MIDR | Reconhecimentos de emergência | CC BY; reconhecimento administrativo não é censo de danos |
| Estudos acadêmicos | Achados e números de estudos citados com recorte declarado | Síntese própria com citação ABNT; estudo não é dado oficial e não se republica o texto do estudo |
| ANATEL | Cobertura móvel por tecnologia e banda larga fixa | Atribuir "ANATEL" com período. Cobertura é declarada pelas prestadoras no sistema da agência |
| SENATRAN | Frota de veículos por tipo | Atribuir "SENATRAN" com mês/ano de referência |
| ANP | Preços de combustíveis nos postos | Atribuir "ANP" com período da coleta. Preço é amostral, não censo de postos |
| SSP-SP | Estatísticas criminais por município | Atribuir "SSP-SP — Secretaria da Segurança Pública de SP" com período. Ocorrência registrada ≠ ocorrência real; manter a ressalva |
| FBDS | Hidrografia, nascentes, APP e uso do solo | Fundação privada: **termos de uso dos dados geoespaciais a conferir na origem** antes de redistribuir camadas. Atribuir "FBDS" |
| Atlas Digital de Desastres (S2iD/Sedec) | Desastres informados pelo município, 2006–2024 | Atribuir "Atlas Digital de Desastres — Sedec/MIDR". Registro depende de decretação/informação municipal: ausência de registro não é ausência de evento |
| MapBiomas | Uso e cobertura da terra 1985–2025 (Coleção 11) | Atribuir "MapBiomas" com coleção e ano; conferir a licença vigente da coleção antes de redistribuir raster/vetor |
| Demais capturas estáticas (SEADE/IPVS, DataGEO SP/IDEA-SP, CNUC/MMA, IPT/CPRM, INEP, CNES, MDS/Censo SUAS, GBIF/iNaturalist, NOAA/CPC ONI, ACEVP) | Indicadores e camadas pontuais listados em `data/fontes-registro.json` | Mesma regra: atribuição à fonte com ano/coleção e conferência dos termos na origem. GBIF/iNaturalist: cada ocorrência mantém a licença do observador/conjunto — não presumir CC0 para o todo. Estudos acadêmicos citados mantêm direitos dos autores; aqui entram como citação e síntese rotulada, nunca como dado oficial |

## Documentos municipais e da Barragem dos Mottas

- **Atos normativos oficiais** (leis, decretos, Plano Diretor LC 56/2022 e
  atos publicados): textos oficiais de uso público; citar número, ano e órgão
  (Prefeitura/Câmara de Guaratinguetá). O Observatório cita e resume — a
  fonte válida para fins jurídicos é a publicação oficial.
- **Planos e estudos técnicos municipais** (PMMA, PLANCONs, plano de
  abastecimento SAEG, macrodrenagem, diagnóstico do Plano Diretor): documentos
  oficiais usados como referência, com citação de título, órgão e ano. Não
  republicar o documento integral neste repositório sem autorização do órgão
  detentor; aqui entram metadados, trechos curtos citados e indicadores
  derivados.
- **Barragem dos Mottas (PSB 2022, PAE e estudos correlatos)**: material de
  **uso oficial** da administração, com informação sensível de segurança de
  barragem. **Não republicar** o documento, suas plantas nem a mancha de
  inundação integral fora do canal oficial; o Observatório publica apenas
  indicadores derivados, a régua visual e o cenário hipotético rotulado como
  triagem, sem substituir o documento oficial nem o plano de ação de
  emergência vigente. Quem precisar do documento deve pedi-lo ao órgão
  responsável (Prefeitura/SAEG/SP Águas, conforme o caso), não a este
  repositório.

## Como citar

Software: ver [`CITATION.cff`](CITATION.cff) (autor, título, versão, data,
URL e repositório). Dados: cite a **fonte original** de cada número, com
período e data de acesso; ao citar um cruzamento ou indicador derivado, cite
também o Observatório com a versão consultada. Exemplo de atribuição mínima
numa republicação: "Chuva: ANA, estação 58204000, 2018–2026; previsão:
Open-Meteo (CC BY 4.0); base cartográfica: © OpenStreetMap contributors
(ODbL); cruzamento: Observatório de Guaratinguetá, v1.12 Beta".

## Sem garantia sobre os dados

Os dados de terceiros são reproduzidos como capturados, com as regras de
qualidade de [`docs/dados-e-fontes.md`](docs/dados-e-fontes.md) (ausência é
`null`, modelo é rotulado, lacuna é declarada). Nenhuma licença deste arquivo
garante exatidão, atualidade ou adequação operacional dos dados de origem —
para decisão oficial, confira a fonte primária.
