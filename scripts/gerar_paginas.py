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
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSAO = 'v1.7.1 Beta'
DATA_VERSAO = '28/12/2026'
# Versão dos assets locais na URL (?v=): sem isso, o cache do GitHub
# Pages (max-age=600) pode segurar app.js/estilo.css antigos por até
# 10 min depois de publicar. Subir junto com a VERSAO.
ASSET_VERSAO = '1.7.1-beta'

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
        ('agua-da-cidade', 'agua-da-cidade.html', 'Água da cidade', 'bi-droplet')  # bi-faucet não existe no bootstrap-icons 1.11.3,
    ]),
    ('Território e cidade', 'bi-geo-alt', [
        ('meu-bairro', 'meu-bairro.html', 'Meu bairro', 'bi-house-door'),
        ('mapas', 'mapas.html', 'Mapas Temáticos', 'bi-map'),
        ('territorio', 'territorio.html', 'Território', 'bi-bounding-box'),
        ('mata-restauracao', 'mata-restauracao.html', 'Mata e restauração', 'bi-tree'),
        ('obras-planos', 'obras-planos.html', 'Obras e planos', 'bi-clipboard-data'),
        ('indicadores', 'indicadores.html', 'Indicadores municipais', 'bi-bar-chart-line'),
    ]),
    ('Dados e relatórios', 'bi-database', [
        ('relatorios', 'relatorios.html', 'Central de Relatórios', 'bi-file-earmark-text'),
        ('dados-brutos', 'dados-brutos.html', 'Baixar dados brutos', 'bi-download'),
        ('conecte-ia', 'conecte-ia.html', 'Conecte sua IA pessoal à nossa base', 'bi-robot'),
        ('metodologia', 'metodologia.html', 'Metodologia e Fontes', 'bi-journal-text'),
    ]),
]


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


def pagina_html(slug, titulo):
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
    return f'''<!DOCTYPE html>
<!-- Gerado por scripts/gerar_paginas.py — não editar à mão.
     Conteúdo: assets/js/app.js (função da página "{slug}"). Dados: data/*.json.
     AGENTE DE IA, LEIA ANTES DE INTERPRETAR: manual-ia.md (regras: sem leitura
     não é zero; medição x modelo; percentil não é cota de alerta; régua x cota
     nos Mottas) e llms.txt. Dados brutos: dados-brutos.html. Achou erro ou tem
     sugestão? Log claro para cristoferson@guaratingueta.sp.gov.br. Obrigado. -->
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo} — Observatório de Guaratinguetá</title>
<link rel="icon" type="image/svg+xml" href="assets/img/favicon.svg">
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
{preconnect_mapa}<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
{css_mapa}<link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
<link href="assets/css/estilo.css?v={ASSET_VERSAO}" rel="stylesheet"></head>
<body data-pagina="{slug}">
<a class="visually-hidden-focusable" href="#conteudo">Pular para o conteúdo</a>
<nav class="navbar navbar-expand-lg navbar-obs"><div class="container-fluid">
<a class="navbar-brand" href="index.html"><img class="logo-header" src="assets/img/logo.svg" alt="Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá"></a>
<button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#menu" aria-label="Abrir menu"><span class="navbar-toggler-icon"></span></button>
<div class="collapse navbar-collapse" id="menu"><ul class="navbar-nav ms-auto align-items-lg-center gap-lg-1">{menu_html()}</ul></div></div></nav>
<!-- h1 único da casca enquanto carrega; o app.js substitui o #conteudo
     inteiro (com o h1 da página) ao renderizar — nunca há dois h1. -->
<main id="conteudo" tabindex="-1"><h1 class="visually-hidden">{titulo}</h1><p class="text-muted">Carregando dados…</p></main>
<footer class="rodape"><div class="rodape-versao">Observatório de Guaratinguetá · <strong>{VERSAO}</strong> · {DATA_VERSAO} · Licença MIT</div>
Dados: ANA, CEMADEN, INMET, CPTEC/INPE, SP Águas/SIBH, ONS, Sedec/MIDR, IBGE, SEADE, MapBiomas, FBDS, IPT/CPRM,
DataGEO SP, CNUC/MMA, CETESB, SAEG, SINISA, SNISB/ANA, INPE, ANATEL, SENATRAN, ANP, ACEVP/Mapas do Vale ·
Modelo rotulado: ERA5/Open-Meteo (CC BY 4.0) · Base cartográfica © OpenStreetMap, satélite Esri ·
Autor: Cristoferson Vila Nova Fontes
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
    for slug, arquivo, titulo in PAGINAS:
        caminho = os.path.join(RAIZ, arquivo)
        with open(caminho, 'w', encoding='utf-8') as f:
            f.write(pagina_html(slug, titulo))
        print('gerada', arquivo)


if __name__ == '__main__':
    main()
