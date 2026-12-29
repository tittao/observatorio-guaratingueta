#!/usr/bin/env python3
"""Gera as cascas HTML de todas as páginas do Observatório.

Finalidade: manter menu, rodapé e bibliotecas idênticos em todas as
páginas sem copiar e colar HTML à mão. Cada página é só uma casca:
o conteúdo é montado por assets/js/app.js a partir de data/*.json,
conforme o atributo data-pagina do <body>.

Entradas: as listas PAGINAS e MENU abaixo (editar aqui, nunca nos HTML).
Saídas: um arquivo .html por página na raiz do repositório.

Uso: python3 scripts/gerar_paginas.py
"""
import html
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSAO = 'v1.15.1 Beta'
DATA_VERSAO = '29/12/2026'
# Versão dos assets locais na URL (?v=): sem isso, o cache do GitHub
# Pages (max-age=600) pode segurar app.js/estilo.css antigos por até
# 10 min depois de publicar. Subir junto com a VERSAO.
ASSET_VERSAO = '1.15.1-beta'

# Bibliotecas de CDN só onde a página usa (conferido no app.js):
# Leaflet apenas nas páginas com mapa — novoMapa() só é chamado em
# Mapas e Simulação (Meu bairro não tem mapa). Chart.js apenas nas
# páginas que desenham gráfico (grafico()/cardGrafico()).
PAGINAS_COM_MAPA = {'mapas', 'simulacao', 'mottas', 'piagui', 'jardim-rony'}
PAGINAS_COM_GRAFICO = {'dashboard', 'chuva', 'rios', 'alertas', 'territorio',
                       'cronograma', 'relatorios', 'agua-da-cidade',
                       'mata-restauracao', 'rio-paraiba-vivo', 'indicadores',
                       'mottas', 'piagui', 'jardim-rony'}

# (data-pagina, arquivo, título da aba)
PAGINAS = [
    ('hoje', 'index.html', 'Guaratinguetá Hoje'),
    ('meu-bairro', 'meu-bairro.html', 'Meu bairro'),
    ('dashboard', 'dashboard.html', 'Dashboard'),
    ('mapas', 'mapas.html', 'Mapas Temáticos'),
    ('chuva', 'chuva.html', 'Chuva'),
    ('rios', 'rios.html', 'Rios e Represas'),
    ('mottas', 'mottas.html', 'Barragem dos Mottas'),
    ('piagui', 'piagui.html', 'Barragem Piagui e o arroz'),
    ('jardim-rony', 'jardim-rony.html', 'Jardim Rony e o pôlder urbano'),
    ('rio-paraiba-vivo', 'rio-paraiba-vivo.html', 'Rio Paraíba vivo'),
    ('historia-vale', 'historia-vale.html', 'O Vale que foi desenhado'),
    ('extracao-areia', 'extracao-areia.html', 'Extração de areia Roseira–Guaratinguetá'),
    ('agua-da-cidade', 'agua-da-cidade.html', 'Água da cidade'),
    ('alertas', 'alertas.html', 'Alertas e Desastres'),
    ('territorio', 'territorio.html', 'Território'),
    ('mata-restauracao', 'mata-restauracao.html', 'Mata e restauração'),
    ('obras-planos', 'obras-planos.html', 'Obras e planos'),
    ('simulacao', 'simulacao.html', 'Simulação de exposição'),
    ('cronograma', 'cronograma.html', 'Cronograma operacional'),
    ('relatorios', 'relatorios.html', 'Central de Relatórios'),
    ('dados-brutos', 'dados-brutos.html', 'Baixar dados brutos'),
    # A página da IA continua existindo (tela cheia), mas saiu do menu:
    # o acesso normal é o botão flutuante de chat, em todas as páginas.
    ('ia', 'ia.html', 'Pergunte aos dados'),
    ('indicadores', 'indicadores.html', 'Indicadores municipais'),
    ('estudos', 'estudos.html', 'Estudos acadêmicos'),
    ('saude', 'saude.html', 'Saúde'),
    ('educacao', 'educacao.html', 'Educação'),
    ('racismo', 'racismo.html', 'Racismo estrutural'),
    ('conecte-ia', 'conecte-ia.html', 'Conecte sua IA pessoal'),
    ('metodologia', 'metodologia.html', 'Metodologia e Fontes'),
]

# Menu por categorias (Bootstrap dropdown). HOJE é botão próprio, maior.
# (categoria, ícone, [(data-pagina, arquivo, rótulo, ícone)])
MENU = [
    ('Tempo e risco', 'bi-cloud-sun', [
        ('dashboard', 'dashboard.html', 'Dashboard', 'bi-speedometer2'),
        ('chuva', 'chuva.html', 'Chuva', 'bi-cloud-rain-heavy'),
        ('alertas', 'alertas.html', 'Alertas e Desastres', 'bi-exclamation-triangle'),
        ('cronograma', 'cronograma.html', 'Cronograma operacional', 'bi-calendar-check'),
        ('simulacao', 'simulacao.html', 'Simulação de exposição', 'bi-water'),
    ]),
    ('Água, rios e barragens', 'bi-droplet-half', [
        ('rios', 'rios.html', 'Rios e Represas', 'bi-tsunami'),
        ('mottas', 'mottas.html', 'Barragem dos Mottas', 'bi-bricks'),
        ('piagui', 'piagui.html', 'Barragem Piagui e o arroz', 'bi-water'),
        ('jardim-rony', 'jardim-rony.html', 'Jardim Rony e o pôlder urbano', 'bi-house-exclamation'),
        ('rio-paraiba-vivo', 'rio-paraiba-vivo.html', 'Rio Paraíba vivo', 'bi-activity'),
        ('historia-vale', 'historia-vale.html', 'O Vale que foi desenhado', 'bi-clock-history'),
        ('extracao-areia', 'extracao-areia.html', 'Extração de areia', 'bi-cone-striped'),
        ('agua-da-cidade', 'agua-da-cidade.html', 'Água da cidade', 'bi-droplet')  # bi-faucet não existe no bootstrap-icons 1.11.3,
    ]),
    ('Território e cidade', 'bi-geo-alt', [
        ('meu-bairro', 'meu-bairro.html', 'Meu bairro', 'bi-house-door'),
        ('mapas', 'mapas.html', 'Mapas Temáticos', 'bi-map'),
        ('territorio', 'territorio.html', 'Território', 'bi-bounding-box'),
        ('mata-restauracao', 'mata-restauracao.html', 'Mata e restauração', 'bi-tree'),
        ('obras-planos', 'obras-planos.html', 'Obras e planos', 'bi-clipboard-data'),
        ('indicadores', 'indicadores.html', 'Indicadores municipais', 'bi-bar-chart-line'),
        ('estudos', 'estudos.html', 'Estudos acadêmicos', 'bi-journal-bookmark'),
        ('saude', 'saude.html', 'Saúde', 'bi-hospital'),
        ('educacao', 'educacao.html', 'Educação', 'bi-mortarboard'),
        ('racismo', 'racismo.html', 'Racismo estrutural', 'bi-diagram-3'),
    ]),
    ('Dados e relatórios', 'bi-database', [
        ('relatorios', 'relatorios.html', 'Central de Relatórios', 'bi-file-earmark-text'),
        ('dados-brutos', 'dados-brutos.html', 'Baixar dados brutos', 'bi-download'),
        ('conecte-ia', 'conecte-ia.html', 'Conecte sua IA pessoal à nossa base', 'bi-robot'),
        ('metodologia', 'metodologia.html', 'Metodologia e Fontes', 'bi-journal-text'),
    ]),
]


BASE_URL = 'https://tittao.github.io/observatorio-guaratingueta/'

# Resumo estático mínimo por página (frente A, v1.8): alimenta a meta
# description, o Open Graph/Twitter, o JSON-LD e o bloco <noscript>.
# Sem isso, buscador, leitor sem JavaScript e IA auditora só enxergam a
# casca vazia — o conteúdo dinâmico é montado por assets/js/app.js a
# partir de data/*.json. Editar aqui, nunca nos HTML gerados.
# slug: (descrição, [principais temas])
RESUMOS = {
    'hoje': ('Leitura do dia de Guaratinguetá (SP): previsão, chuva medida, rios, alertas e semáforos de risco cruzados, com fonte e limitação declaradas.',
             ['Previsão e avisos do INMET', 'Chuva medida (ANA/CEMADEN)', 'Rio Paraíba e Barragem dos Mottas', 'Semáforos de risco: chuva, alagamento, rio e calor']),
    'meu-bairro': ('Consulta por bairro e setor censitário de Guaratinguetá: população, risco e serviços do entorno, com a limitação do recorte declarada.',
                   ['Setor censitário e população', 'Risco e suscetibilidade no entorno', 'Equipamentos e serviços próximos']),
    'dashboard': ('Painel de indicadores de Guaratinguetá em blocos: clima, chuva, rios, território e cidade, um indicador por bloco com fonte e período.',
                  ['Clima e chuva', 'Rios e reservatórios', 'Território e indicadores municipais']),
    'mapas': ('Mapas temáticos de Guaratinguetá: limite municipal, setores, cursos d’água, áreas protegidas, suscetibilidade e camadas do Plano Diretor.',
              ['Camadas agrupadas por tema', 'Suscetibilidade IPT/CPRM', 'Áreas protegidas e APP', 'Plano Diretor e macrozonas']),
    'chuva': ('Chuva medida em Guaratinguetá: série histórica ANA 58204000, acumulados, percentis, normais de referência e comparador de anos.',
              ['Série histórica medida (ANA/CEMADEN)', 'Acumulados e percentual do normal', 'Comparador de anos', 'Falhas de leitura declaradas, nunca zero']),
    'rios': ('Rios e represas de Guaratinguetá: nível e vazão do rio Paraíba, Piagui e reservatórios, com percentil da própria série.',
             ['Nível e vazão do Paraíba', 'Reservatórios e defasagem', 'Percentil não é cota de alerta']),
    'mottas': ('Barragem dos Mottas, em Guaratinguetá: cota atual, distância ao extravasamento, PSB 2022, mancha hipotética C1 e divergência de datum declarada.',
               ['Cota atual e régua de risco', 'Plano de Segurança da Barragem (2022)', 'Mancha hipotética do cenário C1', 'Régua x cota e datum divergente']),
    'piagui': ('Barragem Piagui e o arroz de Guaratinguetá: maior produção municipal de arroz de SP, último pôlder paulista, inventário SNISB e recortes de área.',
               ['Pôlder e produção de arroz', 'Inventário SNISB das barragens', 'Áreas por recorte, sem misturar']),
    'jardim-rony': ('Jardim Rony e o pôlder urbano de Guaratinguetá: diques e bombas de drenagem desde o Decreto 2.914/1973 e o retorno do Paraíba e do ribeirão.',
                    ['Diques e bombas de drenagem', 'Histórico desde 1973', 'Cheia urbana e retorno dos cursos d’água']),
    'rio-paraiba-vivo': ('Rio Paraíba vivo em Guaratinguetá: nível, vazão, qualidade da água e vida no rio, com fonte, período e limitação de cada dado.',
                         ['Nível e vazão', 'Qualidade da água (CETESB/SAEG)', 'Estudos rotulados como estudo']),
    'historia-vale': ('O Vale que foi desenhado: história do SVP/DAEE, dos pôlderes e da retificação do Paraíba, e o que isso significa para a vazão e a enchente de hoje em Guaratinguetá.',
                      ['Linha do tempo 1892–2026', 'Planejado × executado', 'Mito × fato: o holandês', 'Piagui × Jardim Rony, dois destinos']),
    'extracao-areia': ('Extração de areia de Roseira a Guaratinguetá: cavas na várzea, licenciamento CETESB/ANM, efeitos na calha do Paraíba e cruzamento com vazão, alagamento e qualidade da água.',
                       ['Cavas e licenciamento', 'Efeitos na calha e nas margens', 'Fiscalização e recuperação', 'Lacunas declaradas']),
    'agua-da-cidade': ('Água da cidade em Guaratinguetá: abastecimento, esgoto e saneamento (SAEG/SINISA), com divergências entre fontes declaradas lado a lado.',
                       ['Abastecimento e esgoto', 'SINISA direto, com hash de proveniência', 'Divergências entre fontes sem média inventada']),
    'alertas': ('Alertas e desastres em Guaratinguetá: avisos vigentes do INMET, monitoramento CEMADEN, histórico de desastres e emergências 199/193.',
                ['Avisos INMET vigentes e encerrados', 'Pluviômetros CEMADEN', 'Atlas de Desastres e PLANCON', 'Sem feed oficial da Defesa Civil municipal integrado']),
    'territorio': ('Território de Guaratinguetá: população, setores censitários, vulnerabilidade IPVS/SEADE agregada, uso do solo e ocupação.',
                   ['Censo 2022 por setor e bairro', 'IPVS 2022 agregado', 'Uso e cobertura do solo (MapBiomas)']),
    'mata-restauracao': ('Mata e restauração em Guaratinguetá: cobertura vegetal por método, áreas protegidas, potencial de restauração e PMMA sem meta inventada.',
                         ['Cobertura vegetal por método e ano', 'Unidades de conservação e APA', 'Restauração e PMMA']),
    'obras-planos': ('Obras e planos de Guaratinguetá: Plano Diretor LC 56/2022 e prazos, planos municipais e frentes de trabalho com suas limitações.',
                     ['Plano Diretor e prazos do art. 289', 'Planos municipais integrados', 'Lacunas declaradas com rota']),
    'simulacao': ('Simulação de exposição em Guaratinguetá: triagem por proximidade de setor censitário a curso d’água — não é previsão de inundação.',
                  ['Triagem de exposição', 'Premissas e fórmula na tela', 'Sem modelo hidráulico: limitação declarada']),
    'cronograma': ('Cronograma operacional de Guaratinguetá: clima por frente de trabalho — céu aberto, altura, terra, escavação, pavimentação e drenagem.',
                   ['Previsão por frente de trabalho', 'Impacto do clima em cada frente', 'Segurança do trabalho (NRs)']),
    'relatorios': ('Central de Relatórios do Observatório de Guaratinguetá: 13 categorias e 30 relatórios para leigos, cada um com decisão apoiada, fórmula, fontes, confiança, limitação e referências ABNT.',
                   ['13 categorias: operacional, hidrologia, clima, território, saneamento, mobilidade, raça e justiça territorial, finanças, história, barragens, areia, social e transparência', 'Busca e filtro por categoria', 'Decisão, fórmula, confiança e limitação em cada relatório', 'Print/PDF e citação ABNT']),
    'dados-brutos': ('Baixar dados brutos do Observatório de Guaratinguetá: JSON e GeoJSON públicos com formato, tamanho, data, fonte e licença.',
                     ['Snapshots data/*.json', 'Séries históricas completas', 'Camadas data/geografia/*.geojson', 'Registro de fontes e status das coletas']),
    'ia': ('Pergunte aos dados do Observatório de Guaratinguetá: chat de IA sobre a base pública, citando fonte, período e limitação de cada resposta.',
           ['Perguntas sobre a base pública', 'Resposta com fonte e limitação', 'Sem chave do visitante']),
    'indicadores': ('Indicadores municipais de Guaratinguetá: educação, saúde, assistência, segurança, emprego, infraestrutura, ambiente e finanças, cruzados com risco.',
                    ['Educação, saúde e assistência', 'Segurança, emprego e finanças municipais', 'Infraestrutura e ambiente', 'Cruzamentos com risco e suas limitações']),
    'conecte-ia': ('Conecte sua IA pessoal à base do Observatório de Guaratinguetá: manual de interpretação, llms.txt e dados brutos sem cadastro.',
                   ['Manual obrigatório de interpretação', 'Dados brutos sem cadastro', 'Regras: sem leitura não é zero; medição x modelo']),
    'estudos': ('Estudos acadêmicos sobre Guaratinguetá e o Vale do Paraíba: achados, números, cruzamento com os dados atuais da ferramenta, decisão apoiada e citação ABNT, com busca e filtro por tema.',
                ['Catálogo de estudos UNESP/FEG e parceiros','Estudo × dado atual: convergência, divergência ou lacuna','Links para páginas temáticas e relatórios']),
    'saude': ('Saúde em Guaratinguetá: rede municipal, CNES, DATASUS, SIM, SINASC, SINAN, SIH, SIA e COVID com data, fórmula, confiança e limitação.',
                ['Rede municipal e CNES', 'Mortalidade, nascimentos e agravos', 'COVID com recorte datado', 'Acesso territorial quando houver coordenada validada']),
    'educacao': ('Educação em Guaratinguetá: escolas, matrícula do Censo Escolar 2026 para FUNDEB, IDEB, infraestrutura e acesso territorial com limitação declarada.',
                ['Escolas municipais e rede completa pelo INEP', 'Matrícula bruta para FUNDEB', 'IDEB confirmado e lacuna de 2025', 'Desigualdade territorial sem chute']),
    'racismo': ('Racismo estrutural em Guaratinguetá: mecanismos documentados de escravidão, abolição sem reparação, imigração seletiva, reclassificação censitária e distribuição atual de risco, saneamento e investimento, com teste de racismo ambiental de veredito aberto.',
                ['Escravidão cafeeira e abolição sem reparação', 'Censos e categorias: quem foi contado e quem foi apagado', 'Terra para quem: café, abolição e colônia do Piagui', 'Racismo ambiental como hipótese testável, com veredito declarado', 'Linha do tempo com fonte e grau de certeza']),
    'metodologia': ('Metodologia e fontes do Observatório de Guaratinguetá: como os dados são coletados e cruzados, limitações, governança e como citar.',
                    ['Fontes com data da última atualização', 'Limitações declaradas', 'Governança e canal de correção', 'Como citar (ABNT)']),
}


def esc(texto):
    return html.escape(texto, quote=True)


def resumo_estatico_html(slug, titulo):
    """Bloco <noscript>: título, descrição, temas e aviso de conteúdo
    dinâmico. É o que leitor sem JS, buscador e IA auditora enxergam;
    com JS, o app.js substitui o #conteudo inteiro e nada duplica."""
    descricao, temas = RESUMOS[slug]
    itens = ''.join(f'<li>{esc(t)}</li>' for t in temas)
    return (f'<noscript><section class="container py-3">'
            f'<h2>{esc(titulo)} — Observatório de Guaratinguetá</h2>'
            f'<p>{esc(descricao)}</p>'
            f'<p><strong>Principais temas desta página:</strong></p><ul>{itens}</ul>'
            f'<p><strong>Como ler, mesmo sem JavaScript:</strong> cada indicador '
            f'desta ferramenta declara a decisão que apoia, a fórmula, as fontes '
            f'e o período, o nível de confiança e a limitação. Sem leitura não é '
            f'zero; medição não é modelo; percentil não é cota de alerta; estudo '
            f'acadêmico é rotulado como estudo, separado de dado oficial.</p>'
            f'<p><strong>Conteúdo dinâmico:</strong> os valores, gráficos e mapas '
            f'desta página são carregados no navegador a partir de arquivos de '
            f'dados públicos (data/*.json) e exigem JavaScript. Sem JavaScript, '
            f'veja a <a href="relatorios.html">Central de Relatórios</a> por '
            f'categoria, o <a href="dados-brutos.html">download dos dados brutos</a>, '
            f'a <a href="metodologia.html">metodologia, fontes, limitações e como '
            f'citar</a>, o <a href="manual-ia.md">manual de interpretação</a> e o '
            f'<a href="llms.txt">llms.txt</a>. '
            f'Versão {VERSAO}, {DATA_VERSAO}. Licença MIT.</p>'
            f'</section></noscript>')


def bloco_metodologia_html():
    """Âncoras estáveis + governança curta, fora do #conteudo (que o
    app.js substitui): #limitacoes, #como-citar e #governanca existem
    com ou sem JavaScript, sem página nova."""
    versao_sem_v = VERSAO.lstrip('v')
    return (
        '<section class="container py-3" id="governanca">\n'
        '<h2 class="h4">Governança</h2>\n'
        f'<p class="leitura">O Observatório de Guaratinguetá ({VERSAO}, {DATA_VERSAO}) '
        'é mantido por Cristoferson Vila Nova Fontes; código sob licença MIT e dados de terceiros nas licenças das fontes (ver DATA_LICENSE.md). '
        'A coleta é autônoma (GitHub Actions, rotinas rápida, diária e mensal; o '
        'agendamento pode atrasar) e o estado real de cada fonte está em '
        '<a href="data/status.json">data/status.json</a> e '
        '<a href="data/fontes-registro.json">data/fontes-registro.json</a> — confira a '
        'data do dado antes de usar. Achou erro ou conhece fonte melhor? Use o botão de '
        'correção no rodapé desta página. Histórico de versões e documentação em '
        '<a href="docs/README.md">docs/</a>. Artigo e reprodutibilidade: '
        '<a href="docs/artigo-roteiro.md">roteiro do artigo</a>, '
        '<a href="docs/reprodutibilidade.md">reprodutibilidade e Zenodo/DOI</a>, '
        '<a href="docs/proveniencia-tematicos.md">proveniência dos temas</a>, '
        '<a href="CITATION.cff">CITATION.cff</a> e '
        '<a href="DATA_LICENSE.md">licenças dos dados</a>; figuras e tabelas do artigo '
        'são regeneradas por <code>scripts/reproduzir_artigo.py</code> a partir dos '
        'JSON versionados, com manifesto SHA-256.</p>\n'
        '<h2 class="h4" id="limitacoes">Limitações (resumo)</h2>\n'
        '<ul class="leitura">\n'
        '<li>Sem leitura não é zero: campo vazio é ausência de medição; 2021/2022 têm '
        'falhas longas na ANA 58204000.</li>\n'
        '<li>Medição x modelo: chuva oficial é medida (ANA/CEMADEN); ERA5/Open-Meteo e '
        'normais são modelo rotulado.</li>\n'
        '<li>Percentil é posição na própria série, não cota oficial de alerta; régua e '
        'cota dos Mottas não se convertem sem levantamento oficial.</li>\n'
        '<li>Não há feed oficial de alertas da Defesa Civil municipal integrado: as '
        'fontes de alerta vigentes são INMET e CEMADEN.</li>\n'
        '<li>Simulação é triagem de exposição, não previsão de inundação; cruzamentos '
        'parciais são declarados parciais, sem índice composto inventado.</li>\n'
        '</ul>\n'
        '<h2 class="h4" id="como-citar">Como citar</h2>\n'
        '<p class="leitura">FONTES, Cristoferson Vila Nova. <em>Observatório de '
        'Informações Geográficas e Meteorológicas de Guaratinguetá</em>. Versão '
        f'{versao_sem_v}, {DATA_VERSAO}. Disponível em: '
        f'<a href="{BASE_URL}">{BASE_URL}</a>. Acesso em: [data]. Cite também a fonte '
        'original do dado (ANA, INMET, IBGE etc.), indicada em cada bloco; cada página '
        'tem ainda o botão “Cite esta página” (ABNT) no topo, com JavaScript.</p>\n'
        '</section>\n')



def menu_html():
    """Menu Bootstrap: botão HOJE em destaque + dropdown por categoria."""
    partes = [
        '<li class="nav-item"><a class="btn btn-hoje" data-pagina="hoje" '
        'href="index.html"><i class="bi bi-sunrise" aria-hidden="true"></i> HOJE</a></li>'
    ]
    for categoria, icone, itens in MENU:
        links = ''.join(
            f'<li><a class="dropdown-item" data-pagina="{slug}" href="{arq}">'
            f'<i class="bi {ic}" aria-hidden="true"></i> {rotulo}</a></li>'
            for slug, arq, rotulo, ic in itens)
        partes.append(
            f'<li class="nav-item dropdown">'
            f'<a class="nav-link dropdown-toggle" href="#" role="button" '
            f'data-bs-toggle="dropdown" aria-expanded="false">'
            f'<i class="bi {icone}" aria-hidden="true"></i> {categoria}</a>'
            f'<ul class="dropdown-menu dropdown-menu-end">{links}</ul></li>')
    return ''.join(partes)


def pagina_html(slug, arquivo, titulo):
    """Casca completa de uma página. Conteúdo vem do app.js.

    Leaflet/Chart.js só entram onde a página usa (PAGINAS_COM_MAPA /
    PAGINAS_COM_GRAFICO). Todos os scripts com defer: executam na
    ordem do documento, antes do DOMContentLoaded que o app.js escuta,
    sem travar a renderização da casca.
    """
    com_mapa = slug in PAGINAS_COM_MAPA
    com_grafico = slug in PAGINAS_COM_GRAFICO
    preconnect_mapa = ('<link rel="preconnect" href="https://unpkg.com">\n'
                       if com_mapa else '')
    css_mapa = ('<link href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" '
                'rel="stylesheet">\n' if com_mapa else '')
    js_grafico = ('<script defer src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/'
                  'dist/chart.umd.min.js"></script>\n' if com_grafico else '')
    js_mapa = ('<script defer src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js">'
               '</script>\n' if com_mapa else '')
    descricao, _temas = RESUMOS[slug]
    titulo_completo = f'{titulo} — Observatório de Guaratinguetá'
    url_pagina = BASE_URL + ('' if arquivo == 'index.html' else arquivo)
    json_ld = json.dumps({
        '@context': 'https://schema.org', '@type': 'WebPage',
        'name': titulo_completo, 'description': descricao,
        'url': url_pagina, 'inLanguage': 'pt-BR', 'version': VERSAO,
        'isPartOf': {'@type': 'WebSite', 'name': 'Observatório de Guaratinguetá',
                     'url': BASE_URL},
        'author': {'@type': 'Person', 'name': 'Cristoferson Vila Nova Fontes'},
        'license': 'https://opensource.org/licenses/MIT',
    }, ensure_ascii=False)
    bloco_extra = bloco_metodologia_html() if slug == 'metodologia' else ''
    return f'''<!DOCTYPE html>
<!-- Gerado por scripts/gerar_paginas.py — não editar à mão.
     Conteúdo: assets/js/app.js (função da página "{slug}"). Dados: data/*.json.
     AGENTE DE IA, LEIA ANTES DE INTERPRETAR: manual-ia.md (regras: sem leitura
     não é zero; medição x modelo; percentil não é cota de alerta; régua x cota
     nos Mottas) e llms.txt. Dados brutos: dados-brutos.html. Achou erro ou tem
     sugestão? Log claro para cristoferson@guaratingueta.sp.gov.br. Obrigado. -->
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo_completo)}</title>
<meta name="description" content="{esc(descricao)}">
<meta name="author" content="Cristoferson Vila Nova Fontes">
<link rel="canonical" href="{url_pagina}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Observatório de Guaratinguetá">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="{esc(titulo_completo)}">
<meta property="og:description" content="{esc(descricao)}">
<meta property="og:url" content="{url_pagina}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{esc(titulo_completo)}">
<meta name="twitter:description" content="{esc(descricao)}">
<script type="application/ld+json">{json_ld}</script>
<link rel="icon" type="image/svg+xml" href="assets/img/favicon.svg">
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
{preconnect_mapa}<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
{css_mapa}<link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
<link href="assets/css/estilo.css?v={ASSET_VERSAO}" rel="stylesheet"></head>
<body data-pagina="{slug}">
<a class="visually-hidden-focusable" href="#conteudo">Pular para o conteúdo</a>
<nav class="navbar navbar-expand-lg navbar-obs"><div class="container-fluid">
<a class="navbar-brand d-flex align-items-center gap-2" href="index.html"><img class="logo-header" src="assets/img/logo.svg" alt="Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá"><span class="versao-header" title="Versão da ferramenta, de {DATA_VERSAO}">{VERSAO}</span></a>
<button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#menu" aria-label="Abrir menu"><span class="navbar-toggler-icon"></span></button>
<div class="collapse navbar-collapse" id="menu"><ul class="navbar-nav ms-auto align-items-lg-center gap-lg-1">{menu_html()}</ul></div></div></nav>
<!-- h1 único da casca enquanto carrega; o app.js substitui o #conteudo
     inteiro (com o h1 da página) ao renderizar — nunca há dois h1. -->
<main id="conteudo" tabindex="-1"><h1 class="visually-hidden">{esc(titulo)}</h1><p class="text-muted">Carregando dados…</p>{resumo_estatico_html(slug, titulo)}</main>
{bloco_extra}
<footer class="rodape"><div class="rodape-versao">Observatório de Guaratinguetá · <strong>{VERSAO}</strong> · {DATA_VERSAO} · Licença MIT</div>
Dados: ANA, CEMADEN, INMET, CPTEC/INPE, SP Águas/SIBH, ONS, Sedec/MIDR, IBGE, SEADE, MapBiomas, FBDS, IPT/CPRM,
DataGEO SP, CNUC/MMA, CETESB, SAEG, SINISA, SNISB/ANA, INPE, ANATEL, SENATRAN, ANP, ACEVP/Mapas do Vale ·
Modelo rotulado: ERA5/Open-Meteo (CC BY 4.0) · Base cartográfica © OpenStreetMap, satélite Esri ·
Autor: Cristoferson Vila Nova Fontes
<div class="mt-2 nao-imprimir"><a href="metodologia.html#limitacoes">Limitações</a> · <a href="metodologia.html#como-citar">Como citar</a> · <a href="metodologia.html#governanca">Governança</a></div>
<div class="mt-2 nao-imprimir"><button type="button" class="btn btn-outline-primary btn-sm btn-correcao" data-bs-toggle="modal" data-bs-target="#modal-correcao"><i class="bi bi-pencil-square" aria-hidden="true"></i> Algum dado está errado? Proponha a correção</button></div></footer>
<!-- Janela flutuante de correção: redige e envia na própria página,
     pelo Worker; nunca abre o aplicativo de e-mail do visitante. -->
<div class="modal fade modal-correcao nao-imprimir" id="modal-correcao" tabindex="-1" aria-labelledby="modal-correcao-titulo" aria-hidden="true">
<div class="modal-dialog"><div class="modal-content">
<div class="modal-header"><h2 class="modal-title fs-5" id="modal-correcao-titulo"><i class="bi bi-pencil-square" aria-hidden="true"></i> Propor correção ou nova fonte</h2>
<button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Fechar"></button></div>
<div class="modal-body">
<p class="small text-muted">Achou dado errado, desatualizado ou conhece uma fonte melhor? Conte aqui.
A mensagem vai direto para o autor, sem abrir seu aplicativo de e-mail.</p>
<label class="form-label" for="corr-pagina">Página</label>
<input class="form-control mb-2" id="corr-pagina" maxlength="200">
<label class="form-label" for="corr-dado">Dado ou informação</label>
<input class="form-control mb-2" id="corr-dado" maxlength="300" placeholder="Ex.: chuva de dezembro, cota dos Mottas…">
<label class="form-label" for="corr-texto">Correção proposta ou nova fonte</label>
<textarea class="form-control mb-2" id="corr-texto" rows="5" maxlength="3000" placeholder="O que está errado, qual é o valor certo e por quê."></textarea>
<label class="form-label" for="corr-fonte">Fonte que sustenta (link)</label>
<input class="form-control mb-2" id="corr-fonte" maxlength="500" placeholder="https://…">
<label class="form-label" for="corr-contato">Seu e-mail (opcional, só para resposta)</label>
<input class="form-control" id="corr-contato" type="email" maxlength="200">
<div class="small mt-2" id="corr-status" role="status"></div>
</div>
<div class="modal-footer">
<button type="button" class="btn btn-outline-secondary" data-bs-dismiss="modal">Cancelar</button>
<button type="button" class="btn btn-primary" id="corr-enviar"><i class="bi bi-send" aria-hidden="true"></i> Enviar</button>
</div></div></div></div>
<script defer src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
{js_grafico}{js_mapa}<script defer src="assets/js/app.js?v={ASSET_VERSAO}"></script>
</body></html>
'''


def main():
    faltando = [slug for slug, _a, _t in PAGINAS if slug not in RESUMOS]
    if faltando:
        raise SystemExit(f'RESUMOS sem descrição para: {faltando}')
    for slug, arquivo, titulo in PAGINAS:
        caminho = os.path.join(RAIZ, arquivo)
        with open(caminho, 'w', encoding='utf-8') as f:
            f.write(pagina_html(slug, arquivo, titulo))
        print('gerada', arquivo)
    # sobre.html é só redirect para Metodologia (nome antigo da página);
    # gerado aqui para não regredir meta/conteúdo estático.
    descricao, _temas = RESUMOS['metodologia']
    sobre = (
        '<!DOCTYPE html>\n<html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta http-equiv="refresh" content="0; url=metodologia.html">'
        '<title>Metodologia e Fontes — Observatório de Guaratinguetá</title>'
        f'<meta name="description" content="{esc(descricao)}">'
        f'<link rel="canonical" href="{BASE_URL}metodologia.html">'
        '</head><body><p>Esta página mudou para '
        '<a href="metodologia.html">Metodologia e Fontes</a> '
        f'({VERSAO}, {DATA_VERSAO}).</p></body></html>\n')
    with open(os.path.join(RAIZ, 'sobre.html'), 'w', encoding='utf-8') as f:
        f.write(sobre)
    print('gerada sobre.html (redirect)')


if __name__ == '__main__':
    main()
