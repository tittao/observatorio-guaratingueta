# Histórico canônico — formato

Estes JSON são a **fonte canônica versionada** dos dados do Observatório.
Os snapshots que o site consome (`data/*.json`) são derivados deles por
`scripts/gerar_snapshots.py`. O banco local `alertas.db` (52 MB, com séries
horárias) **não** é commitado; ele foi semeado aqui uma vez por
`scripts/coletores/semear_historico.py` e depois quem mantém é o GitHub
Actions (`scripts/coletores/rapido.py` de hora em hora e
`scripts/coletores/diario.py` às 05h40 BRT), só com biblioteca padrão do
Python e fontes públicas, sem nenhum segredo de coleta.

## Regras

- **Vazio nunca vira zero.** Sem leitura é `null` (ANA), `-` no CEMADEN e
  `--` na CETESB não gravam valor; zero suspeito do ONS (nível e volume
  zerados juntos) é descartado. Zero gravado é zero medido.
- **Merge idempotente por chave** (data, código do aviso, id do foco...):
  rodar o coletor de novo com a mesma resposta não duplica nem altera.
  Janela sobreposta (14 dias na ANA/SIBH) auto-cura dia que chegou
  atrasado, e nunca substitui um dia por outro com menos leituras.
- **Validação antes de gravar**: esquema e faixa por campo; registro fora
  da faixa é descartado e contado no `data/status.json`, nunca corrigido
  por chute.
- **Isolamento por fonte**: uma fonte fora do ar não derruba as outras;
  o `data/status.json` guarda última coleta OK, erro e falhas seguidas
  por fonte, e o workflow abre issue após 3 falhas seguidas.
- **Sem dados pessoais.** SMS da Defesa Civil entram só com data, tipo e
  texto público da mensagem.

## Arquivos

Formato geral: `{meta: {fonte, unidades, notas, semeado_em}, ...}` e séries
como listas de listas com `colunas` nomeando cada posição (compacto:
~2,2 MB no total). Datas em `AAAA-MM-DD` (dia local, salvo indicação).

| Arquivo | Conteúdo | Atualização |
|---|---|---|
| `chuva-ana.json` | Chuva diária ANA 58204000 `[data, chuva_mm, leituras_15min]` + normais Climate-Data.org (modelo) | diário, janela 14d |
| `rios-ana.json` | Paraíba 58204000 e Piagui 58212150: nível médio/máx/mín (cm), vazão média/máx (m³/s), leituras (Piagui + chuva) | diário, janela 14d |
| `sibh.json` | SP Águas/SIBH `2D-067` Mottas, `2D-006` Rio Comprido, `D2-088` pluviômetro: `[data, valor, valor_max, valor_min, leituras]` **brutos** | diário, janela 15d |
| `reservatorios-ons.json` | ONS diário de Paraibuna, Santa Branca, Jaguari e Funil: nível, volume útil %, vazões | diário (CSV do ano) |
| `cemaden.json` | Diário por estação `[data, chuva_mm, leituras, origem]`, acumulados correntes 1–96h (retenção 120 dias) e alertas | horário + fechamento diário |
| `inmet-avisos.json` | Avisos INMET que abrangem o geocode 3518404 | horário |
| `oni.json` | NOAA/CPC ONI `[temporada, ano, oni, fase]` desde 1950 | diário |
| `era5.json` | ERA5 diário via Open-Meteo Archive (modelo, rotulado) | diário, janela 15d |
| `cetesb-ar.json` | IQAr CETESB estação Guaratinguetá `[data_hora, indice, poluente, coletado_em]` | diário |
| `inpe-focos.json` | Focos de calor INPE/BDQueimadas no município | diário (hoje+ontem) |
| `previsoes.json` | Previsões guardadas CPTEC, INMET e Open-Meteo (conferência previsão × medido) | diário/horário |
| `saeg-qualidade.json` | Qualidade mensal da água distribuída SAEG, por sistema CR-* | diário, quando há mês novo |
| `referencias.json` | Atlas de Desastres, SMS Defesa Civil, MapBiomas, IBGE, IPVS, FBDS, CETESB água | manual/anual |

## Correções que este formato carrega

- **Unidade dos Mottas (SIBH 2D-067)**: até 2025-07-31 a API devolve nível
  em cm (~230–430); de 2025-08-01 em diante, cota altimétrica em cm
  (~57.000 = ~570 m; extravasamento 582,14 m). O histórico guarda o valor
  bruto; a conversão para cota em m (`valor/100`) só vale para
  `valor > 10000`. Antes disso não há datum conhecido: a série de cota do
  snapshot fica `null` nesses dias, em vez dos ~3–4 m que a conversão
  cega produzia.
- **Campo de fim do INMET**: `data_fim` da API é a meia-noite do dia
  final; o fim real é `fim` (com hora, ex. `23:59`), e o início é
  `inicio`. O coletor usa `inicio`/`fim`.
- **CEMADEN diário**: não há API pública de histórico (só formulário com
  captcha). Até nov/2026 o diário vem dos CSVs retroativos
  (`origem: "csv"`). Depois, é derivado dos acumulados de 1h coletados de
  hora em hora (`origem: "acc1h"`), só fechando o dia com cobertura
  ≥ 20 das 24 horas — dia incompleto não vira total.

## Consumir de fora

`data/status.json` (na raiz de `data/`) diz, por fonte, `status`,
`ultima_coleta_ok`, `ultima_tentativa`, `falhas_seguidas`, `erro` e
contadores da última coleta. Quem consome (ex.: a Gaia, no banco local)
baixa `status.json` + `historico/*.json` do site publicado e faz upsert
idempotente — ver `consultar_observatorio.py` na pasta do banco local.
