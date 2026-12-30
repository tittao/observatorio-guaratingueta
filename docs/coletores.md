# Coletores autônomos

Versão documentada: **v1.21.1 Beta, 30/12/2026**.

A ferramenta se atualiza sozinha no GitHub Actions, sem depender de máquina
local. Nenhum segredo de coleta: todas as fontes são públicas.

## Rotinas e cadência real

O `cron` é o horário **pedido** ao GitHub; a execução **real** atrasa pelo
schedule do GitHub Actions. A cadência anunciada no site e aqui é a real
(observada em dez/2026), não a do cron:

- **Coletor rápido** (`coletor-rapido.yml`, cron de hora em hora):
  **execução real a cada 4–7 h**. Avisos INMET, alertas e pluviômetros
  CEMADEN, previsão Open-Meteo (modelo rotulado) e, desde a v1.21.1, a
  janela da ANA de 14 dias terminando ontem (chuva da estação 58204000
  e nível/vazão do Paraíba e do Piagui), com a mesma função do coletor
  diário: só dias fechados, vazio nunca tratado como zero e merge
  idempotente por número de leituras. Com isso o dia anterior fecha
  logo na primeira rodada da manhã, sem depender da agenda do diário.
- **Coletor diário** (`coletor-diario.yml`, cron 05h40 BRT):
  **execução real ~12h40 BRT** (12h14–12h56 em 25–27/12/2026). ANA (chuva,
  nível, vazão), SP Águas/SIBH (Mottas, Rio Comprido), ONS (4 reservatórios
  da bacia), CPTEC e INMET (previsão), CETESB (ar), INPE (focos de calor),
  ERA5 (modelo), ONI/El Niño, SAEG mensal (qualidade da água distribuída),
  BCB (IPCA/Selic) e fechamento do diário CEMADEN. Para a ANA, o diário
  segue como rede de segurança da coleta rápida (v1.21.1): mesma janela,
  mesmo merge, e o histórico não duplica quando os dois coletam o mesmo
  dia. Até a v1.21, como só o diário coletava a ANA e ele roda depois do
  meio-dia, a chuva exibida de manhã costumava ser de anteontem; a data
  vai sempre junto do número.
- **Coletor mensal** (`coletor-mensal.yml`, cron dia 12): Siconfi/Tesouro
  (finanças municipais; RREO bimestral, RGF quadrimestral) e, desde a
  v1.7, mobilidade (SENATRAN frota + ANP preços/vendas), saneamento
  (SINISA), barragens (SNISB/ANA), internet (ANATEL) e INPE/CPTEC
  (PRODES/DETER, BDQueimadas, SISAM, Brazil Data Cube). Cada fonte falha
  isolada e preserva o bloco anterior; nome de empreendedor pessoa
  física nunca é coletado no SNISB.

Código em `scripts/coletores/` (só biblioteca padrão do Python):
`rapido.py`, `diario.py`, `mensal.py`, `comum.py` (validação, status,
registro de fontes, trava de monotonicidade), `fontes.py`, `bcb.py`,
`siconfi.py`, `mobilidade.py`, `saneamento.py`, `barragens.py`,
`internet.py`, `inpe.py`, `semear_historico.py`, `verificar_falhas.py` e
`qc.py` (QC pluviométrico, ver Regras de qualidade).

## Regras de qualidade

- **Validar antes de gravar**: resposta fora do formato esperado não entra;
  o último dado bom permanece e a falha fica registrada.
- **Vazio nunca vira zero**: ausência de leitura é `null` na série e aparece
  na cobertura, não na soma.
- **Trava de monotonicidade**: nenhum coletor nem o gerador de snapshots
  grava por cima de arquivo mais novo. Se o objeto a gravar tiver
  `ultima_coleta_ok` (por fonte, no status) ou última data de dado anterior
  à do arquivo existente, a gravação é recusada com log
  `[MONOTONICIDADE]`, o arquivo fica intacto e a falha aparece no status
  (snapshot recusado faz `gerar_snapshots.py` sair com código 2). É a rede
  de segurança contra o rollback de 28/12/2026, quando um zip manual com
  `data/` velho sobrescreveu os dados dos robôs. A trava não substitui o
  checklist de publicação abaixo.
- **Commit só quando muda**: rodada sem novidade não gera commit.
- **Falha parcial não perde a rodada** (v1.6): se uma fonte ou o gerador
  de snapshots falhar no meio, o workflow commita o que já foi coletado
  e **depois** reprova o job — a falha aparece, mas o dado bom não se
  perde no runner. Antes, um erro derrubava o commit da rodada inteira.
- **Robô nunca deleta `data/`** (v1.6): se a coleta apagar arquivo de
  `data/`, o passo de commit restaura do HEAD e avisa (`::warning::`),
  commitando só o resto. Deleção legítima é manual e nomeada, fora do
  coletor. Push que não entra após 3 tentativas falha o passo (nada de
  job verde sem commit).
- **Status por fonte**: cada rodada grava certo/erro, detalhe e contagem em
  `data/status.json` (mantém 20 rodadas; a página Metodologia e Fontes
  exibe as últimas 5) e carimba a data em `data/fontes-registro.json`.
- **Frescor gerado pelos coletores** (v1.21.1): `data/frescor.json` é
  derivado de `data/status.json` por `scripts/gerar_frescor.py`, rodado ao
  fim de cada rodada (rápido, diário e mensal), sempre do status do
  próprio repositório. Ele **nunca entra no zip de publicação** (está na
  lista de voláteis de `scripts/conferir_publicacao.py`). Motivo: até a
  v1.21 o frescor só era gerado na montagem local das versões, e a
  montagem da v1.21 o gerou da cópia local de status, congelada em
  23/12/2026; o zip publicado regrediu o frescor do site para 23/12
  embora o status do repositório já estivesse em 29/12. A montagem local
  (`scripts/gerar_canonico.py`) usa a mesma função de montagem
  (`scripts/frescor.py`), sem divergir, mas o arquivo dela não é o que
  vai ao ar.
- **Alerta de falha**: três falhas seguidas da mesma fonte abrem issue
  automática no repositório.
- **Degradação honesta**: fonte velha continua visível com selo de atraso
  (verde/âmbar/vermelho) na tabela de fontes; nunca é apresentada como dado
  de hoje.
- **Avisos INMET vigentes e futuros**: o snapshot guarda os avisos vigentes
  **e** os futuros já conhecidos (`fim >= geração`); quem filtra o que está
  vigente no instante da exibição é o navegador, por `inicio`/`fim` em BRT.
  Aviso vencido some da tela mesmo com snapshot velho, e aviso que entra em
  vigência amanhã aparece amanhã mesmo sem coleta nova. Aviso **encerrado/
  substituído** (`encerrado`) fica fora de vigentes mesmo com `fim` futuro
  — na tela e no contexto da IA (auditoria da v1.5: 2 Ondas de Calor de
  23/12 encerradas seguiam "vigentes"). Datas com `Z`/offset
  são convertidas de UTC para BRT de verdade (nunca só removendo o `Z`).
- **Dia parcial ANA**: dia com menos de 96 leituras (15 min; Piagui, 48) é
  marcado `parcial=true` no snapshot — o total subestima o dia e não passa
  por dia fechado.
- **Salto de datum**: mudança de patamar do nível ≥ 100 cm em até 3 dias sem
  vazão correspondente (ausente, variação < 20% ou sentido contrário) é
  tratada como provável troca de régua/sensor: o coletor nomeia no log, o
  snapshot marca `qualidade.status = suspeita_salto_datum`, suspende o
  percentil de nível (null, com o valor cru rotulado em `qualidade`) e
  carrega a ressalva até a fonte confirmar o datum. Caso real: Piagui,
  325,9 cm em 21/12/2026 → 138,8 cm em 23/12, vazão null.
- **QC pluviométrico automatizado** (`scripts/coletores/qc.py`, rodado por
  `gerar_snapshots.py` sobre ANA + CEMADEN): consistência temporal/espacial
  no espírito do controle de qualidade OMM (WMO-No. 8)/ANA, com limiares
  locais declarados no código e publicados no snapshot — sequência zero
  (>30 dias < 0,2 mm/dia, maioria na estação chuvosa out–mar) divergindo
  das vizinhas, gotejamento contínuo (>10 dias entre 0,2 e 3,0 mm/dia) e
  desvio mensal >50% da mediana das vizinhas (mês com ≥25 dias de leitura,
  mediana de referência ≥50 mm e vizinhas coerentes entre si, para duas
  estações falhando juntas não marcarem as boas) — mais a lista fixa
  auditada de períodos conhecidos com motivo (ANA set–nov/2019; Santa Luzia
  dez/2021–10/mar/2022; São Benedito fev/2024 e nov/2026; Esperança 2026).
  Dia/mês/ano suspeito sai `qualidade='suspeito'` em `chuva.json`/
  `cemaden.json` com regra, motivo e evidência no bloco `qc`; o bruto
  (`serie_diaria`, totais) é preservado, e o trecho suspeito fica fora de
  sequência seca/chuvosa, climatologia mensal, recordes (extremos/janelas)
  e distribuição diária, com antes/depois em `qc.efeito_antes_depois`.
  Efeito na ANA: a "sequência seca recorde" de 81 dias (set–nov/2019, falha
  do pluviômetro) sai e a maior sequência seca passa a 35 dias
  (23/jun–27/jul/2021); medianas climatológicas de set/out/nov sobem de
  30,2/154,5/160,2 para 34,6/192,0/178,9 mm. Auditoria offline:
  `python3 scripts/coletores/qc.py`.
- **Diário CEMADEN derivado das janelas de 24 h**: o `acc1h` da fonte vem
  nulo e o rápido roda a cada 4–7 h, então somar acc1h nunca fecha o dia.
  O diário é derivado de `acc24h/48h/72h/96h` dos acumulados correntes:
  cada amostra gera 4 janelas de 24 h (acc24 e as diferenças), e para cada
  dia local escolhe-se a janela mais próxima da fronteira do dia
  (deslocamento ≤ 6 h), rotulada `origem=acc24h_janela` no histórico, com
  `leituras` = horas da janela dentro do dia. É estimativa rotulada, não
  medição horária somada; dia sem janela aceitável fica buraco, nunca zero.
  Se o acc1h voltar preenchido, a soma horária (cobertura ≥ 20 h) vence.

## Fontes novas: BCB e Siconfi

- **BCB/SGS** (`bcb.py`, no coletor diário): IPCA mensal (série 433, desde
  jan/2010) como deflator de valores históricos e meta Selic (série 432,
  diária desde jan/2015, em blocos de 5 anos porque a API recusa janela
  diária longa). Grava `data/historico/bcb.json`, com o IPCA acumulado em
  12 meses derivado. IPCA é índice nacional, não inflação municipal.
- **Siconfi/Tesouro** (`siconfi.py`, no coletor mensal): finanças municipais
  de Guaratinguetá (`id_ente=3518404`) — RREO Anexos 01/02 (balanço
  orçamentário e despesa por função), RGF Anexos 01/02 (pessoal e dívida)
  e DCA anual, ano corrente e anterior. Grava `data/historico/siconfi.json`
  com os itens como a fonte publica. Período não publicado é ausência,
  nunca zero.
- **Pipeline de finanças** (v1.6): `data/financas.json` é **gerado** dos
  históricos (`historico/siconfi.json`, `historico/bcb.json` e IBGE) a
  cada rodada que os atualiza, com versão e `gerado_em` no arquivo —
  não é foto congelada. As chaves por bimestre/ano mudam
  (`rreo_2026_5o_bimestre` → 6º → `rreo_2027_...`); tela e IA leem a
  chave vigente dinamicamente, sem nome fixo no código.
- **Teste offline** dos dois, sem rede e sem tocar `data/`:
  `python3 scripts/coletores/bcb.py --teste-offline` e
  `python3 scripts/coletores/siconfi.py --teste-offline` gravam um exemplo
  sintético rotulado em `/tmp`. Dado sintético nunca entra no histórico.

## Publicação manual (zip): checklist — nunca levar nem apagar `data/`

O zip de publicação leva **código e documentos, nunca dados**. Os dados são
dos robôs. Dois acidentes reais em 28/12/2026: sobrescrever `data/` com a
cópia local causou rollback (20 arquivos regrediram para 23/12) e a
publicação da v1.5 **apagou** os dados voláteis (25 arquivos removidos,
14 das 21 páginas em tela de erro por ~4 min). Antes de subir:

1. Monte o zip **sem** a pasta `data/` inteira — sem `data/status.json`,
   sem `data/frescor.json` (derivado do status pelos coletores, v1.21.1),
   sem `data/historico/`, sem snapshots `data/*.json`, sem
   `data/meteorologia/`, sem `data/indice-dados.json`. (Camada de mapa nova
   em `data/geografia/` é a única exceção, e entra nomeada, arquivo a
   arquivo, nunca a pasta toda.)
2. Confira a lista de arquivos do zip (`unzip -l`) antes de extrair por
   cima do repositório: nenhum caminho começando com `data/` fora da
   exceção acima.
3. Extraia **sem apagar a pasta `data/` existente** — nada de deletar a
   pasta para "substituir" pelo zip. O zip não tem `data/`, então
   extrair por cima não pode remover dado nenhum; se removeu, algo foi
   apagado à mão.
4. `git status` e confira o diff: se algum `data/*.json` aparecer
   modificado ou **deletado** sem ser camada nova nomeada, **pare** — é
   dado volátil vazando ou sumindo; restaure com `git checkout -- data/`
   e investigue antes de qualquer `git add`.
5. Rode a conferência automática e só publique com ela aprovada:

   ```bash
   python3 scripts/conferir_publicacao.py
   ```

   Ela recusa publicação com deleção ou regressão em `data/` e confere
   versão/rodapé dos HTML gerados. Se ela reprovar, não force: corrija
   a causa (quase sempre é `data/` vazando do zip ou pasta apagada).
6. Se um dia for preciso restaurar dados, restaure do commit dos robôs no
   GitHub, nunca da cópia local.
7. A trava de monotonicidade é a última rede, não o procedimento: se ela
   recusar gravação depois de uma publicação, houve rollback — investigue
   antes de forçar qualquer coisa.

## Fontes estáticas

Capturas datadas (planos municipais, DataGEO, ACEVP, Censo, educação, saúde,
infraestrutura, estudos) entram por scripts `scripts/gerar_*.py` a partir
das extrações com proveniência, e constam na tabela de fontes com a data da
captura. Atualizar uma fonte estática é recapturar, regenerar o snapshot e
registrar a nova data — o histórico do repositório guarda a versão anterior.
