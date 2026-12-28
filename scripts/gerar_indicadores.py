#!/usr/bin/env python3
"""Gera data/indicadores.json a partir das capturas de indicadores municipais.

Finalidade: transformar as extrações com proveniência guardadas fora do
repositório (~/workspace/user/clima/alertas/fontes/indicadores/*.json) num
snapshot compacto para a página Indicadores, relatórios e IA, com os
cruzamentos centrais calculados aqui (equipamento x risco, alagamento x
chuva já vem cruzado da captura, censo por bairro).
Entradas: fontes/indicadores/*.json e data/geografia/risco-ig-inundacao.geojson.
Saída: data/indicadores.json. Uso: python3 scripts/gerar_indicadores.py
Regras: nada inventado; lacuna da captura é republicada como lacuna com rota;
conta derivada é rotulada como conta da ferramenta.
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'scripts', 'coletores'))
from comum import VERSAO  # noqa: E402  (carimbo único, v1.8 Beta)
BASE = os.path.expanduser('~/workspace/user/clima/alertas/fontes/indicadores')

TEMAS = [
    ('educacao', 'educacao.json'), ('saude', 'saude.json'),
    ('assistencia', 'assistencia-social.json'), ('seguranca', 'seguranca.json'),
    ('emprego', 'emprego-empresas.json'),
    ('viaria', '01-malha-viaria-pavimentacao.json'),
    ('transporte_iluminacao', '02-pontos-onibus-iluminacao.json'),
    ('lixo', '03-coleta-lixo-ecopontos.json'),
    ('zoneamento', '04-zoneamento-plano-diretor.json'),
    ('loteamentos', '05-loteamentos-aprovados.json'),
    ('esgoto', '06-esgoto-ete.json'),
    ('nascentes', '07-nascentes-corregos-canalizados.json'),
    ('arborizacao', '08-arborizacao.json'),
    ('fauna_flora', '09-fauna-flora.json'),
    ('alagamentos', '10-historico-alagamentos.json'),
    ('raios', '11-raios.json'),
    ('calor', '12-temperatura-ilhas-de-calor.json'),
]


def carregar(nome):
    with open(os.path.join(BASE, nome), encoding='utf-8') as f:
        return json.load(f)


def meta(d):
    return {'fonte': d.get('fonte'), 'orgao': d.get('orgao'), 'url': d.get('url'),
            'periodo': d.get('periodo'), 'acessado_em': d.get('acessado_em')}


def dentro_poligono(lon, lat, anel):
    """Ray casting simples; anel é lista de [lon, lat]."""
    dentro = False
    n = len(anel)
    for i in range(n):
        x1, y1 = anel[i]
        x2, y2 = anel[(i + 1) % n]
        if (y1 > lat) != (y2 > lat):
            x = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if lon < x:
                dentro = not dentro
    return dentro


def cruzar_assistencia_risco(assistencia):
    """Equipamentos SUAS com coordenada x polígonos de risco IG inundação.

    Escolas e unidades de saúde vieram sem coordenada na captura: o
    cruzamento delas fica como lacuna declarada, não geocodificado no chute.
    """
    caminho = os.path.join(RAIZ, 'data/geografia/risco-ig-inundacao.geojson')
    with open(caminho, encoding='utf-8') as f:
        geo = json.load(f)
    poligonos = []
    for feat in geo['features']:
        g = feat['geometry']
        partes = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for parte in partes:
            poligonos.append(parte[0])
    dentro, fora, sem_coord = [], 0, 0
    for r in assistencia['registros']:
        if r.get('lat') is None or r.get('lon') is None:
            sem_coord += 1
            continue
        if any(dentro_poligono(r['lon'], r['lat'], p) for p in poligonos):
            dentro.append({'nome': r['nome'], 'tipo': r['tipo'], 'bairro': r.get('bairro')})
        else:
            fora += 1
    return {'equipamentos_suas_em_risco_ig_inundacao': dentro,
            'equipamentos_suas_fora': fora, 'sem_coordenada': sem_coord,
            'metodo': 'ponto em polígono sobre a camada risco IG inundação '
                      '(DataGEO, simplificada para a web); coordenada do Censo '
                      'SUAS normalizada na captura — conferir no mapa',
            'lacuna_escolas_saude': 'escolas municipais e unidades de saúde '
                      'vieram sem coordenada; cruzamento com risco aguarda '
                      'INEP/CNES georreferenciado (rota nas lacunas de cada tema)'}


def main():
    saida = {'versao': VERSAO, 'gerado_em': '2026-12-24',
             'meta': {'fonte': 'Capturas públicas de 24/12/2026 (ver cada tema)',
                      'periodo': 'conforme cada tema',
                      'cobertura': 'Guaratinguetá (SP), IBGE 3518404',
                      'ressalvas': 'Lacuna declarada não é zero; estudo é estudo; '
                                   'OSM é piso colaborativo, não cadastro oficial.'},
             'temas': {}, 'lacunas': []}
    for chave, arquivo in TEMAS:
        d = carregar(arquivo)
        tema = {'meta': meta(d), 'agregados': d.get('agregados', {}),
                'lacunas': d.get('lacunas', [])}
        if chave in ('educacao', 'saude', 'assistencia'):
            tema['registros'] = d.get('registros', [])
        if chave == 'seguranca':
            tema['serie_anual'] = d.get('registros', [])
            # Mensal por natureza é pesado e fica na captura; a tela usa a série anual.
            tema['agregados'] = {k: v for k, v in tema['agregados'].items()
                                 if k != 'mensal_por_natureza'}
        saida['temas'][chave] = tema
        for lac in d.get('lacunas', []):
            saida['lacunas'].append({'tema': chave, 'lacuna': lac})

    # Censo 2022: bairros IBGE resumidos (população e domicílios do básico).
    censo = carregar('censo-2022-setor-bairro.json')
    bairros = []
    for b in censo['agregados'].get('bairros_ibge', []):
        bas = b.get('basico', {})
        def num(v):
            try:
                return int(float(str(v).replace(',', '.')))
            except (TypeError, ValueError):
                return None
        bairros.append({'bairro': b.get('nm_bairro'), 'area_km2': b.get('area_km2'),
                        'populacao': num(bas.get('v0001')),
                        'domicilios': num(bas.get('v0002'))})
    bairros.sort(key=lambda x: -(x['populacao'] or 0))
    saida['censo'] = {'meta': meta(censo),
                      'setores': censo['agregados'].get('setores_censitarios'),
                      'populacao_total': censo['agregados'].get('populacao_soma_setores_v0001'),
                      'bairros': bairros, 'lacunas': censo.get('lacunas', [])}

    # Estudos acadêmicos: catálogo completo, rotulado como estudo.
    estudos = carregar('estudos-academicos.json')
    saida['estudos'] = {'total': estudos.get('total'), 'aviso': estudos.get('aviso'),
                        'lista': estudos.get('estudos', [])}

    # Cruzamentos centrais.
    saida['cruzamentos'] = {
        'equipamentos_x_risco': cruzar_assistencia_risco(carregar('assistencia-social.json')),
    }

    # Resumo compacto para o contexto em camadas da IA (Worker).
    t = saida['temas']
    saida['resumo_ia'] = {
        'educacao': {'escolas_municipais': t['educacao']['agregados'].get('escolas_municipais_listadas'),
                     'ideb': t['educacao']['agregados'].get('ideb_rede_municipal'),
                     'meta': t['educacao']['meta']},
        'saude': {'unidades': t['saude']['agregados'], 'meta': t['saude']['meta']},
        'assistencia': {'equipamentos': t['assistencia']['agregados'],
                        'x_risco': saida['cruzamentos']['equipamentos_x_risco']},
        'seguranca_serie_anual': t['seguranca'].get('serie_anual', [])[-10:],
        'emprego': t['emprego']['agregados'],
        'viaria': t['viaria']['agregados'], 'lixo': t['lixo']['agregados'],
        'esgoto': t['esgoto']['agregados'], 'zoneamento': t['zoneamento']['agregados'],
        'alagamentos': {'resumo': t['alagamentos']['agregados'].get('resumo'),
                        'eventos_recentes': t['alagamentos']['agregados'].get('eventos', [])[-8:]},
        'fauna_flora': t['fauna_flora']['agregados'],
        'censo_bairros_top10': bairros[:10],
        'estudos_total': saida['estudos']['total'],
        'lacunas_resumo': [l['tema'] for l in saida['lacunas']],
    }

    destino = os.path.join(RAIZ, 'data/indicadores.json')
    with open(destino, 'w', encoding='utf-8') as f:
        json.dump(saida, f, ensure_ascii=False, separators=(',', ':'))
    print('gerado', destino, os.path.getsize(destino), 'bytes;',
          len(saida['lacunas']), 'lacunas;',
          'SUAS em risco IG:', len(saida['cruzamentos']['equipamentos_x_risco']
                                   ['equipamentos_suas_em_risco_ig_inundacao']))


if __name__ == '__main__':
    main()
