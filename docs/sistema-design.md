# Sistema de design do Observatório (v1.18)

Documento normativo de diagramação. Vale para todas as páginas e para
qualquer bloco novo. Foi escrito antes do código da v1.18, a pedido do
autor, depois da reprovação da v1.17: mudar a cor do cartão não é
redesign. Redesign é anatomia, hierarquia, ritmo e tamanho de gráfico.

## 1. Princípios

1. Cada bloco responde a uma pergunta do leitor. Se o bloco não
   responde a pergunta nenhuma, ele sai ou vira detalhe recolhível.
2. Número sem contexto é ruído. Todo número principal carrega, na
   mesma tela e sem clique: o que ele mede, comparado a quê, e por
   que importa para quem mora na cidade.
3. Gráfico é parte do cartão, não enfeite da página. O gráfico mora
   dentro do cartão do número que ele explica, com tamanho fixo e
   proporcional à quantidade de dados que mostra.
4. Cor de tema é parcimônia: uma cor por tema, usada no selo, no
   número e na série principal do gráfico. O resto é neutro. Página
   inteira pintada da cor do tema cansa e apaga a hierarquia.
5. Texto longo se organiza, não se despeja. Lista com mais de seis
   itens vira cartões compactos com busca, acordeão ou linha do
   tempo. Tabela só para dado tabular de verdade, e sempre contida.
6. O leitor médio lê a manchete e o número. O técnico abre o detalhe.
   As duas camadas existem, nessa ordem.

## 2. Anatomia única do cartão principal (cartao-v18)

Todo cartão principal de indicador segue esta ordem, sem exceção:

1. Cabeçalho: ícone do tema (Bootstrap Icons) e selo curto do tema,
   em caixa alta, na cor do tema. Selo nomeia o tema, nunca o
   conceito analítico interno. Exemplo: o tema da página racismo.html
   se chama Desigualdades em selo, menu, título e metadado.
2. Manchete: uma pergunta ou afirmação curta em linguagem comum
   (até 90 caracteres). É a frase que o leitor retém.
3. Número: o valor em destaque, com unidade e símbolo direto
   (%, R$, mm). Formato brasileiro, tabular.
4. Zona de visualização: altura fixa conforme a classe (ver seção
   3). Contém gráfico de verdade: barras de comparação, rosca,
   linha de série, barra de proporção ou medidor. Visualização
   proporcional ao dado: comparação pede barras lado a lado na
   mesma escala; parte de um todo pede rosca ou barra empilhada;
   série temporal pede linha; fração de um total pede barra de
   proporção com o total nomeado.
5. Contexto: uma ou duas frases leigas. Diz o que o número significa
   na prática e qual é a comparação que o torna legível.
6. Rodapé do cartão: fonte e período, em corpo menor, separado por
   linha tracejada. Detalhe técnico (fórmula, confiança, limitação)
   em elemento recolhível, fechado por padrão.

Cartão sem visualização só é permitido em dois casos: lacuna
declarada (cartão tracejado, com a rota de fechamento) e nota de
status sem número (vai para bloco de texto, não para a grade de
cartões).

## 3. Tamanhos de gráfico (classes fixas)

- `grafico-mini` (120 px): dentro de cartão de grade, até 6 pontos
  ou 4 barras.
- `grafico` (190 px): cartão largo ou bloco de série principal.
- `grafico-medio` (250 px): bloco editorial com texto ao lado.
- `grafico-rosca` (240 px de altura, largura máxima de 320 px,
  centralizado na sua coluna): rosca nunca ocupa sozinha um bloco
  de largura total. Rosca vive em layout de duas colunas
  (`layout-viz`): texto e barras de um lado, rosca do outro.
- Barra de comparação em CSS (`barra-comp`): duas a quatro linhas,
  mesma escala, valor ao fim da linha.
- Barra de proporção: componente Progress do Bootstrap, com o total
  nomeado no contexto (exemplo: 25 de 27 unidades).
- Medidor: Progress do Bootstrap com máximo declarado na manchete
  ou no contexto (exemplo: IDEB em escala de 0 a 10).

Gráfico com menos de 3 pontos não vira linha: vira barras ou
medidor. Gráfico nunca fica menor que a sua legenda.

## 4. Escala tipográfica

- h1: 1,65 rem, peso 750. Um por página.
- h2 de seção: 1,15 rem, peso 700, com ícone do tema.
- Manchete do cartão: 1,05 rem, peso 700.
- Número do cartão: 1,9 rem, peso 800, cor do tema.
- Número herói (painel de abertura): 3,2 rem.
- Contexto: 0,95 rem, cor de texto secundária forte.
- Fonte e detalhe: 0,8 rem, cor muted. Nada abaixo de 0,8 rem.

## 5. Cores por tema

A cor do tema vive na variável `--tema` (definida por
`body[data-tema]`) e aparece em: selo, número, borda superior fina
do cartão, série principal dos gráficos e links de seção. Fundos
suaves (`--tema-suave`) só em selo e em faixa de destaque, nunca no
cartão inteiro. Severidade (risco, alerta) tem paleta própria e
não se mistura com a cor do tema.

## 6. Tabelas e blocos longos

- Tabela de até 6 linhas e 4 colunas pode viver aberta.
- Tabela maior entra em `tabela-contida`: altura máxima de 420 px,
  rolagem interna, cabeçalho fixo, zebra suave. A página não rola
  quilômetros por causa de uma tabela.
- Lista de estudos, referências ou itens com título e descrição
  vira `lista-estudos`: busca no topo e cartões compactos de uma
  linha de título, autoria, selo de recorte e uma frase de achado.
- Sequência cronológica vira `linha-tempo`: trilho vertical, ano em
  destaque na cor do tema, evento ao lado. Nunca tabela.
- Texto corrido de seção: no máximo dois parágrafos abertos por
  bloco. O resto vai para acordeão do Bootstrap ou detalhe técnico.

## 7. Componentes do Bootstrap adotados

O site já carrega Bootstrap 5.3 e Bootstrap Icons. A v1.18 passa a
usar de fato, onde cada um ajuda:

- Grade (`row`, `col-*`) e utilitários de espaçamento e flex
  (`d-flex`, `gap-*`, `mt-*`, `mb-*`) em vez de CSS próprio
  equivalente.
- `card` como base estrutural dos cartões compactos de lista.
- `progress` para proporção e medidor (seção 3).
- `accordion` para blocos longos de perguntas, etapas e detalhes
  que não precisam nascer abertos.
- `badge` para selos de recorte e de estado, sempre com texto.
- `list-group` para listas curtas de leitura rápida.
- `table` com `table-striped` e `table-sm` dentro de
  `tabela-contida` e de `table-responsive`.
- `details` nativo continua apenas no detalhe técnico curto.

## 8. Ritmo de página

Ordem padrão de uma página temática:

1. Título, subtítulo de uma frase e, quando houver, painel herói.
2. Grade de cartões principais (a resposta rápida da página).
3. Blocos editoriais com gráfico ao lado do texto (`layout-viz`).
4. Mapa temático da página, quando o dado tem território.
5. Séries e comparações completas.
6. Listas longas organizadas (estudos, linha do tempo, cruzamentos).
7. Indicadores para decidir, lacunas, fontes e detalhe técnico.

Nenhuma seção nova entra no fim por padrão: ela entra na posição
que esta ordem manda.

## 9. Checklist de revisão de página

Antes de fechar uma página, conferir no resultado renderizado:

- [ ] Todo cartão principal tem ícone, manchete, número,
      visualização, contexto e fonte.
- [ ] Nenhum gráfico está pequeno demais para a sua legenda, nem
      sozinho num bloco largo vazio.
- [ ] Nenhuma tabela aberta passa de 6 linhas sem contenção.
- [ ] Nenhum selo, menu ou título usa nome interno de conceito no
      lugar do nome do tema.
- [ ] A cor do tema aparece com parcimônia e a hierarquia se lê
      em preto e branco.
- [ ] Em 360 px de largura, nada estoura e nenhum gráfico some.

## 10. Adendo v1.19: o cartão frase

A v1.18 padronizou o cartão, mas as páginas temáticas que nasceram
antes dela (História do Vale, Extração de Areia) seguiram com o modelo
antigo: rótulo em caixa alta, número gigante colorido e texto miúdo
embaixo. O autor reprovou nos prints: o cartão não diz nada para quem
lê. A v1.19 aposenta esse modelo nas páginas temáticas e cria o
cartão frase (`cartaoFrase` no app.js):

1. Cabeçalho: ícone e selo curto do tema, como no cartão v1.18.
2. Frase manchete: uma frase completa com sentido, em linguagem
   comum (campo `frase` do dado). O número principal mora dentro da
   frase, destacado em negrito na cor do tema (campo `destaque`,
   que precisa ser trecho literal da frase). Não há número gigante
   solto: quem lê só a frase já entendeu o cartão.
3. Contexto: a nota do dado, como no cartão v1.18.
4. Visualização quando o dado tem: barras de canvas, comparação em
   CSS com unidade qualquer (`comparacao-unidade` e `barras-css`,
   via `barrasUnidade`), proporção ou medidor. Cartão de fato
   qualitativo ou de estado (convenção vencida, posição honesta da
   cidade) pode viver só da frase, desde que a frase carregue o fato.
5. Rodapé: fonte da página, como no cartão v1.18.

Regras que nascem com o adendo:

- Grade de mosaico fecha a linha de 12 sem buraco (`spansGrade`):
  fileiras de 3 em p4; última fileira com 2 vira p6 + p6; com 1,
  p12; com mais de 4 cartões, a primeira fileira é herói p8 + p4.
- Gráfico de série em página temática tem altura editorial contida
  (`grafico-serie`, 180 px) e não se repete em tabela aberta embaixo:
  os valores moram na tabela recolhível que o próprio gráfico gera.
  Série de até 4 pontos vira barras, nunca linha.
- Um mesmo número medido tem uma apresentação canônica por página.
  Bloco incorporado de outra página não repete o cartão principal
  do hospedeiro (caso da vazão do Paraíba em Rios, v1.19).
- Página temática declara sua ordem editorial no subtítulo: o que
  vem primeiro é o assunto; o resto é complementar e diz que é
  complementar (caso do arroz no Piagui, v1.19).

## 11. Adendo v1.20: regras da revisão do autor

1. Nenhum gráfico ocupa a página inteira. Gráfico vive em altura
   editorial contida, ao lado ou abaixo do texto que o explica.
   Exceção aprovada pelo autor: o formato grande das barragens, que
   fica como está.
2. Barra de progresso pode seguir, sempre em tamanho contido.
3. A mesma informação não aparece duas vezes no mesmo cartão nem na
   mesma página em duas visualizações diferentes. Se o número já está
   no mosaico, o bloco injetado com o mesmo número sai.
4. Valor ausente nunca aparece como código técnico ("None",
   "undefined", vazio de programação). Ausência vira lacuna escrita em
   linguagem comum, com a rota de fechamento quando houver.
5. Metodologia e Dados brutos (Fontes) são páginas técnicas: tabela
   inteira, sem contenção e sem barra de rolagem interna.
6. Blocos de série de Saúde e Educação vivem em grade de duas
   colunas; bloco com tabela larga ocupa a linha, gráfico não.
   Série com escala conhecida declara a escala (IDEB vai de 0 a 10).
7. Estudo científico só entra na vitrine (página de Estudos, seções
   temáticas e Indicadores) se o número dele é exibido e comparado
   com a base atual. Os demais ficam na bibliografia técnica da
   página de Estudos, com citação ABNT e motivo registrado no
   catálogo (campo vitrine de data/indicadores.json).

## 12. Adendo v1.22: grades fechadas e ordem de página

Correções ditadas pelo autor por prints em 30/12/2026, valendo para
todas as páginas temáticas:

1. Cartão só de texto não ocupa meia linha. Seção sem número e sem
   tabela vira texto corrido de largura cheia, fora de cartão e fora
   de grade (classe texto-corrido). Seção com tabela segue em cartão
   de largura cheia.
2. Bloco de meia largura nunca fica sozinho na linha: nas séries de
   Saúde e Educação, bloco sem tabela anda em par, e o que sobra sem
   par ocupa a linha inteira.
3. Trio de indicadores para decidir fica numa linha só (três colunas
   de 4). Contagem ímpar maior fecha com uma fileira de três no fim;
   nenhuma fileira termina com um cartão só em meia largura.
4. Grade de cartões de mesmo tipo é uniforme: mesmo número por linha
   e mesma largura (frentes do Cronograma: p3, quatro por linha no
   desktop).
5. Lacunas declaradas fecham a página temática: nenhum bloco novo
   entra depois do cartão de fontes e lacunas.
6. Título de seção tem respiro reforçado (margem superior de 2,1rem)
   e camada própria: nunca nasce colado no cartão anterior.
7. Mapas temáticos abrem em estado mínimo: grupos de camadas
   retraídos e só o limite municipal ligado.
