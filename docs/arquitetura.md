# Arquitetura

Versão documentada: **v1.15.1 Beta, 29/12/2026**.

## Visão geral

O Observatório é um **site estático** (HTML, CSS e JavaScript sem build),
hospedado no GitHub Pages, alimentado por arquivos JSON versionados no
próprio repositório. Não há servidor de aplicação nem banco de dados em
produção: a "base de dados" pública são os JSON em `data/`, e o histórico
canônico das séries fica em `data/historico/`.

```
Fontes públicas (ANA, INMET, CEMADEN, SIBH, ONS, IBGE, INEP, CNES, OSM...)
        │  coleta agendada (GitHub Actions)
        ▼
Coletores Python (scripts/coletores/) ── validação ──► data/historico/*.json
        │                                                    │
        └──────────────► scripts/gerar_*.py ──► snapshots data/*.json
                                                     │
        GitHub Pages ◄── commit só quando muda ◄─────┘
             │
   Navegador: cascas HTML + assets/js/app.js monta cada página
             │
   IA "Pergunte aos dados": Cloudflare Worker (chave em segredo)
   lê os mesmos JSON públicos e responde com fonte e período
```

## Componentes

- **Cascas HTML** geradas por `scripts/gerar_paginas.py` (menu, rodapé,
  bibliotecas idênticos; não editar à mão). Cada página declara
  `data-pagina` e o conteúdo é montado por uma função `paginaX()` em
  `assets/js/app.js`.
- **Snapshots** `data/*.json`: retratos prontos para as telas, gerados dos
  históricos e das capturas. Cada bloco carrega `meta` com fonte, período,
  cobertura e ressalvas.
- **Histórico canônico** `data/historico/`: séries completas versionadas,
  semeadas uma vez do banco local de trabalho e acrescidas pelos coletores.
- **Registro e status**: `data/fontes-registro.json` (cada fonte e sua última
  atualização) e `data/status.json` (log das rodadas de coleta).
- **Worker de IA** (`worker/worker.js`, publicado na Cloudflare): guarda a
  chave do Gemini em segredo, monta contexto factual em camadas a partir dos
  JSON públicos e limita o uso por IP. O visitante não precisa de chave.
- **Manual para IAs** (`manual-ia.md`, `llms.txt`): portas de conexão para
  agentes externos baixarem a cópia dos dados e interpretarem corretamente.

## Avaliação: o site estático sustenta a ferramenta?

Avaliada em 24/12/2026, com a entrada de educação, saúde, infraestrutura e
indicadores sociais. **Recomendação: manter o site estático.**

- O volume é pequeno (dezenas de MB de JSON/GeoJSON) e a leitura é pública e
  sem login: CDN de páginas estáticas entrega isso com custo zero e sem
  superfície de ataque de servidor.
- A atualização é em lote (horária/diária), não transacional: coletor que
  grava arquivo e commita é mais simples e auditável que API com banco —
  cada atualização vira um commit inspecionável, o que é um ganho de
  transparência para dado público.
- O cruzamento pesado (equipamento x risco, infraestrutura x
  vulnerabilidade) é feito na geração dos snapshots, não no navegador nem
  em servidor: o resultado publicado já é o indicador, com método declarado.
- Limites reais do modelo: consulta ad hoc sobre a base inteira não existe
  (quem precisa baixa os dados brutos ou pergunta à IA); camada geográfica
  muito detalhada precisa ser simplificada para a web; e a IA depende de um
  Worker externo para guardar a chave. Nenhum desses limites pede troca de
  arquitetura hoje.
- Gatilhos para reavaliar: necessidade de login/área restrita, escrita por
  usuários (denúncia georreferenciada, por exemplo), séries em tempo real
  sub-horárias de muitas estações, ou volume de dados que estoure o
  repositório. Nesse caso, o passo natural é manter o site estático e
  acrescentar um serviço pequeno ao lado (como já é o Worker), não reescrever
  a ferramenta.

## Convenções de código

Cabeçalho de finalidade/entradas/saídas em cada arquivo principal;
comentários de seção e de regra de negócio junto do código que a aplica;
texto externo passa por `esc()` antes de virar HTML; número sem leitura é
`null` e vira "—" na tela, nunca zero. Pensado para auditoria por pessoa ou
por outra IA.
