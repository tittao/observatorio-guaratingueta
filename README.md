# Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá

Aplicação web estática de inteligência territorial e climática do município, para uso operacional da
Secretaria de Obras e Serviços Municipais, de outros órgãos e consulta cidadã. Autor: Cristoferson Vila Nova Fontes. Licença MIT.

**Estado: reconstrução local para validação (dez/2026).** A v0.1 publicada foi reprovada no teste do usuário
(mapa com base pedindo chave, camada de cursos d'água quebrada, dashboard e relatórios pobres). Esta versão
reconstrói telas, dados e relatórios sobre o banco de clima local; nada sobe ao GitHub antes da validação local.

## Como testar localmente

```bash
cd ~/workspace/observatorio-guaratingueta
python3 scripts/gerar_snapshots.py   # regenera data/*.json a partir do banco de clima
python3 -m http.server 8000
# abrir http://localhost:8000
```

Abrir o HTML direto do disco não funciona: o navegador bloqueia a leitura dos JSON locais.

## Telas

Hoje, Dashboard (blocos fracionados, um indicador por bloco), Mapas Temáticos, Chuva (série histórica),
Rios e Represas, Alertas e Desastres, Território, Simulação de exposição (triagem), Cronograma operacional,
Central de Relatórios e Metodologia e Fontes.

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

`.github/workflows/atualizar-dados.yml` roda às 06h, 11h e 16h (America/Sao_Paulo) coletando Open-Meteo e
avisos INMET para `data/meteorologia/`. Os snapshots ricos dependem do banco local e são regenerados por
`scripts/gerar_snapshots.py` antes de cada publicação.
