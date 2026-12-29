# AGENTS.md, regras permanentes do projeto

## Diretriz acadêmica (Titão, 28/12/2026)

1. Metodologia acadêmica verificável em toda a documentação: método
   descrito antes do resultado, fórmula, limiar, janela, cobertura e
   limitação declarados, de forma que terceiro possa refazer a conta.
2. Bibliografia potente com estudiosos acadêmicos da área, além das
   fontes e dos dados. Citação só entra conferida na fonte, em ABNT,
   em lista. DOI só entra confirmado; DOI não confirmado é declarado
   como não confirmado, nunca inventado.
3. Sem travessões no meio do texto na documentação e nos textos novos.
   Usar vírgula, dois pontos, ponto final ou parênteses. Hífen em
   intervalo de páginas e em palavra composta continua normal.
4. Nenhum número sem fonte e período. Vazio nunca é tratado como zero.
   Chuva somente de Guaratinguetá, estação ANA 58204000.

## Fundação de dados (v1.16 Beta)

1. Valor de referência vive no registro canônico
   (data/canonico.json), gerado por scripts/gerar_canonico.py.
   Indicador síntese vive no motor (data/motor-indicadores.json).
   Página, relatório, dashboard e Worker consomem os dois arquivos e
   não redigitam número de síntese.
2. Regra de precedência: população residente e composição por cor ou
   raça são as do Censo 2022 (contagem). Estimativa anual do IBGE
   entra rotulada como estimativa e nunca substitui a contagem.
3. Arquivo novo só entra na base com registro no catálogo
   (data/catalogo-dcat.jsonld e data/indice-dados.json), com recorte
   territorial declarado (município, setor, ponto ou trecho).
4. Card principal sem número, série e comparação não está pronto.
   Lacuna se declara como lacuna, com rota de fechamento.
5. Menu segue o critério: operacional e risco do dia; água e
   barragens; território e cidade; temas sociais, história e estudos;
   dados, relatórios e metodologia. Página nova entra no grupo e na
   posição do critério, nunca no fim por padrão.
6. Zip de publicação nunca inclui data/ volátil de coletor. Antes de
   fechar zip, auditoria completa e bateria de perguntas de ouro
   (scripts/teste_ia_ouro.py) na camada local.
