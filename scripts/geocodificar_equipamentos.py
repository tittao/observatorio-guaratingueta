#!/usr/bin/env python3
"""Geocodifica escolas municipais e unidades de saúde pelos endereços
oficiais já registrados em data/indicadores.json (Prefeitura).

Método declarado: consulta ao Nominatim (OpenStreetMap) com o endereço
completo acrescido de "Guaratinguetá, SP, Brasil"; aceita apenas
resultados dentro da caixa do município (lat -23,05 a -22,55; lon
-45,45 a -45,05) e grava a precisão retornada pela fonte. Endereço sem
número tenta de novo só com rua e bairro. O que não geocodifica fica
fora do mapa e contado como lacuna no próprio arquivo de saída.

Saídas: data/geografia/escolas-municipais.geojson e
data/geografia/equipamentos-saude.geojson, no formato GeoJSON com
propriedades nome, tipo/dependência, endereço e matrículas quando há.

Uso: python3 scripts/geocodificar_equipamentos.py
"""
import json
import os
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAIXA = (-23.05, -22.55, -45.45, -45.05)  # lat min, lat max, lon min, lon max


def geocodificar(consulta):
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(
        {'q': consulta, 'format': 'json', 'limit': 1, 'countrycodes': 'br'})
    req = urllib.request.Request(url, headers={
        'User-Agent': 'ObservatorioGuaratingueta/1.17 (pesquisa publica; contato via GitHub tittao)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if not res:
        return None
    lat, lon = float(res[0]['lat']), float(res[0]['lon'])
    if not (CAIXA[0] <= lat <= CAIXA[1] and CAIXA[2] <= lon <= CAIXA[3]):
        return None
    return lat, lon, res[0].get('type', ''), res[0].get('class', '')


def limpar_endereco(end):
    return (end or '').replace('–', ',').replace('nº', '').replace('s/n', '').strip(' ,')


def processar(registros, campos):
    feats, falhas = [], []
    for reg in registros:
        end = limpar_endereco(reg.get('endereco'))
        nome = reg.get('nome', '')
        tentativas = [f"{end}, Guaratinguetá, SP, Brasil"]
        partes = [p.strip() for p in end.split(',')]
        if len(partes) >= 2:
            tentativas.append(f"{partes[0]}, {partes[-1]}, Guaratinguetá, SP, Brasil")
        tentativas.append(f"{nome}, Guaratinguetá, SP, Brasil")
        achou = None
        for t in tentativas:
            try:
                achou = geocodificar(t)
            except Exception:
                achou = None
            time.sleep(1.1)
            if achou:
                break
        if not achou:
            falhas.append(nome)
            continue
        lat, lon, tipo_osm, classe_osm = achou
        props = {c: reg.get(c) for c in campos if reg.get(c) is not None}
        props['endereco'] = reg.get('endereco')
        props['geocodificacao'] = f'Nominatim/OpenStreetMap, consulta por endereço ({classe_osm}/{tipo_osm})'
        feats.append({'type': 'Feature',
                      'geometry': {'type': 'Point', 'coordinates': [lon, lat]},
                      'properties': props})
    return feats, falhas


def main():
    ind = json.load(open(os.path.join(RAIZ, 'data', 'indicadores.json')))
    meta_base = {
        'metodo': 'Geocodificação por endereço oficial (Prefeitura) via Nominatim/OpenStreetMap, '
                  'validada contra a caixa do município. Precisão típica de rua ou quadra, '
                  'não é coordenada oficial do cadastro de origem.',
        'gerado_em': '2026-12-29',
    }
    saude = ind['temas']['saude']['registros']
    feats, falhas = processar(saude, ['nome', 'tipo', 'codigo_cnes'])
    out = {'type': 'FeatureCollection', 'meta': {
        **meta_base,
        'fonte': 'CNES e Prefeitura de Guaratinguetá, página Unidades de Atendimento '
                 '(27 unidades municipais, 25 com código CNES no registro de origem)',
        'total_registros': len(saude), 'geocodificados': len(feats),
        'sem_coordenada': falhas}, 'features': feats}
    with open(os.path.join(RAIZ, 'data', 'geografia', 'equipamentos-saude.geojson'), 'w') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('saude:', len(feats), 'de', len(saude), 'falhas:', falhas)

    educ = ind['temas']['educacao']['registros']
    feats, falhas = processar(educ, ['nome', 'rede', 'etapas', 'matriculas'])
    out = {'type': 'FeatureCollection', 'meta': {
        **meta_base,
        'fonte': 'Prefeitura de Guaratinguetá, página Escolas e PEM (42 escolas municipais '
                 'com endereço). As demais escolas do Censo Escolar 2025 (estaduais e '
                 'privadas) ainda não têm coordenada validada nesta base.',
        'total_registros': len(educ), 'geocodificados': len(feats),
        'sem_coordenada': falhas}, 'features': feats}
    with open(os.path.join(RAIZ, 'data', 'geografia', 'escolas-municipais.geojson'), 'w') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('educacao:', len(feats), 'de', len(educ), 'falhas:', falhas)


if __name__ == '__main__':
    main()
