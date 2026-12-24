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
VERSAO = 'v1.2 Beta'
DATA_VERSAO = '24/12/2026'

# (data-pagina, arquivo, título da aba)
PAGINAS = [
    ('hoje', 'index.html', 'Guaratinguetá Hoje'),
    ('meu-bairro', 'meu-bairro.html', 'Meu bairro'),
    ('dashboard', 'dashboard.html', 'Dashboard'),
    ('mapas', 'mapas.html', 'Mapas Temáticos'),
    ('chuva', 'chuva.html', 'Chuva'),
    ('rios', 'rios.html', 'Rios e Represas'),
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
    ('Água e rios', 'bi-droplet-half', [
        ('rios', 'rios.html', 'Rios e Represas', 'bi-tsunami'),
        ('rio-paraiba-vivo', 'rio-paraiba-vivo.html', 'Rio Paraíba vivo', 'bi-activity'),
        ('agua-da-cidade', 'agua-da-cidade.html', 'Água da cidade', 'bi-faucet'),
    ]),
    ('Território', 'bi-geo-alt', [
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
        'href="index.html"><i class="bi bi-sunrise"></i> HOJE</a></li>'
    ]
    for categoria, icone, itens in MENU:
        links = ''.join(
            f'<li><a class="dropdown-item" data-pagina="{slug}" href="{arq}">'
            f'<i class="bi {ic}"></i> {rotulo}</a></li>'
            for slug, arq, rotulo, ic in itens)
        partes.append(
            f'<li class="nav-item dropdown">'
            f'<a class="nav-link dropdown-toggle" href="#" role="button" '
            f'data-bs-toggle="dropdown" aria-expanded="false">'
            f'<i class="bi {icone}"></i> {categoria}</a>'
            f'<ul class="dropdown-menu dropdown-menu-end">{links}</ul></li>')
    return ''.join(partes)


def pagina_html(slug, titulo):
    """Casca completa de uma página. Conteúdo vem do app.js."""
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
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<link href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" rel="stylesheet">
<link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
<link href="assets/css/estilo.css" rel="stylesheet"></head>
<body data-pagina="{slug}">
<nav class="navbar navbar-expand-lg navbar-obs"><div class="container-fluid">
<a class="navbar-brand" href="index.html"><img class="logo-header" src="assets/img/logo.svg" alt="Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá"></a>
<button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#menu" aria-label="Abrir menu"><span class="navbar-toggler-icon"></span></button>
<div class="collapse navbar-collapse" id="menu"><ul class="navbar-nav ms-auto align-items-lg-center gap-lg-1">{menu_html()}</ul></div></div></nav>
<main id="conteudo"><p class="text-muted">Carregando dados…</p></main>
<footer class="rodape"><div class="rodape-versao">Observatório de Guaratinguetá · <strong>{VERSAO}</strong> · {DATA_VERSAO} · Licença MIT</div>
Dados: ANA, CEMADEN, INMET, CPTEC/INPE, SP Águas/SIBH, ONS, Sedec/MIDR, IBGE, SEADE, MapBiomas, FBDS, IPT/CPRM,
DataGEO SP, CNUC/MMA, CETESB, SAEG, ACEVP/Mapas do Vale ·
Modelo rotulado: ERA5/Open-Meteo (CC BY 4.0) · Base cartográfica © OpenStreetMap, satélite Esri ·
Autor: Cristoferson Vila Nova Fontes
<div class="mt-2 nao-imprimir"><a class="btn btn-outline-primary btn-sm" href="mailto:cristoferson@guaratingueta.sp.gov.br?subject=Observat%C3%B3rio%20de%20Guaratinguet%C3%A1%20%E2%80%94%20corre%C3%A7%C3%A3o%20ou%20nova%20fonte%20de%20dado&body=P%C3%A1gina%3A%20%0ADado%20ou%20informa%C3%A7%C3%A3o%3A%20%0ACorre%C3%A7%C3%A3o%20proposta%20ou%20nova%20fonte%3A%20%0AFonte%20que%20sustenta%20(link)%3A%20%0A"><i class="bi bi-pencil-square"></i> Algum dado ou informação está errado? Clique aqui para enviar uma mensagem propondo a correção ou uma nova fonte de dado</a></div></footer>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="assets/js/app.js"></script>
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
