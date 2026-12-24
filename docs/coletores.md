# Coletores autônomos

A ferramenta se atualiza sozinha no GitHub Actions, sem depender de máquina
local. Nenhum segredo de coleta: todas as fontes são públicas.

## Rotinas

- **Coletor rápido, de hora em hora** (`coletor-rapido.yml`): avisos INMET,
  alertas e pluviômetros CEMADEN, previsão Open-Meteo (modelo rotulado).
- **Coletor diário, às 5h40 BRT** (`coletor-diario.yml`): ANA (chuva, nível,
  vazão), SP Águas/SIBH (Mottas, Rio Comprido), ONS (4 reservatórios da
  bacia), CPTEC e INMET (previsão), CETESB (ar), INPE (focos de calor),
  ERA5 (modelo), ONI/El Niño e SAEG mensal (qualidade da água distribuída).

Código em `scripts/coletores/` (só biblioteca padrão do Python):
`rapido.py`, `diario.py`, `comum.py` (validação, status, registro de fontes),
`fontes.py`, `semear_historico.py` e `verificar_falhas.py`.

## Regras de qualidade

- **Validar antes de gravar**: resposta fora do formato esperado não entra;
  o último dado bom permanece e a falha fica registrada.
- **Vazio nunca vira zero**: ausência de leitura é `null` na série e aparece
  na cobertura, não na soma.
- **Commit só quando muda**: rodada sem novidade não gera commit.
- **Status por fonte**: cada rodada grava certo/erro, detalhe e contagem em
  `data/status.json` (mantém 20 rodadas; a página Metodologia e Fontes
  exibe as últimas 5) e carimba a data em `data/fontes-registro.json`.
- **Alerta de falha**: três falhas seguidas da mesma fonte abrem issue
  automática no repositório.
- **Degradação honesta**: fonte velha continua visível com selo de atraso
  (verde/âmbar/vermelho) na tabela de fontes; nunca é apresentada como dado
  de hoje.

## Fontes estáticas

Capturas datadas (planos municipais, DataGEO, ACEVP, Censo, educação, saúde,
infraestrutura, estudos) entram por scripts `scripts/gerar_*.py` a partir
das extrações com proveniência, e constam na tabela de fontes com a data da
captura. Atualizar uma fonte estática é recapturar, regenerar o snapshot e
registrar a nova data — o histórico do repositório guarda a versão anterior.
