# Central de Relatórios — arquitetura (v1.15.1 Beta, 29/12/2026)

27 relatórios em 12 categorias: operacional diário; hidrológico; clima e
extremos; território e vulnerabilidade; saneamento e saúde ambiental;
mobilidade e segurança; finanças e gestão; história e patrimônio;
barragens e pôlderes; areia e calha; educação, saúde e social;
transparência e dados abertos.

Cada relatório abre com ficha: categoria, decisão apoiada, fórmula/regra,
fontes e período, nível de confiança, limitação e citação ABNT. Texto por
regra a partir dos snapshots, sem IA. Linguagem comum antes do número,
tabelas, conclusão quando aplicável, referências ABNT em lista, carimbo de
emissão e carimbo por fonte (última coleta OK de status.json; carimbo
velho aparece como velho). Print/PDF pela caixa do navegador e copiar texto.

Busca por texto e filtro por categoria na página; link direto por
`relatorios.html?tipo=<id>` e boletim do bairro por `?setor=<setor>`.
Catálogo e geradores em `assets/js/app.js` (`CATALOGO_REL`,
`paginaRelatorios`); relatório novo entra no catálogo com a ficha completa
antes de entrar no menu.
