#!/usr/bin/env python3
"""Segunda passada de geocodificação dos equipamentos que a primeira
passada (scripts/geocodificar_equipamentos.py) não localizou.

Método declarado: tenta, nesta ordem, a rua sem número no Nominatim
(OpenStreetMap), o nome do equipamento no Photon (base OpenStreetMap)
e o bairro no Photon. Cada ponto grava a precisão obtida (rua, nome
ou bairro). Ponto de bairro é centróide aproximado do bairro, serve
para leitura territorial e não para localizar o prédio. O que nem o
bairro resolve continua fora do mapa, listado em sem_coordenada.

Uso: python3 scripts/geocodificar_pass2.py
"""
import json
import os
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAIXA = (-23.05, -22.55, -45.45, -45.05)


def _get(url):
    req = urllib.request.Request(url, headers={
        'User-Agent': 'ObservatorioGuaratingueta/1.17 (pesquisa publica; contato via GitHub tittao)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def _na_caixa(lat, lon):
    return CAIXA[0] <= lat <= CAIXA[1] and CAIXA[2] <= lon <= CAIXA[3]


def nominatim(q):
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(
        {'q': q, 'format': 'json', 'limit': 1, 'countrycodes': 'br'})
    res = _get(url)
    if res:
        lat, lon = float(res[0]['lat']), float(res[0]['lon'])
        if _na_caixa(lat, lon):
            return lat, lon
    return None


def photon(q):
    url = 'https://photon.komoot.io/api/?' + urllib.parse.urlencode(
        {'q': q, 'limit': 3, 'lat': -22.81, 'lon': -45.19})
    res = _get(url)
    for f in res.get('features', []):
        lon, lat = f['geometry']['coordinates']
        if _na_caixa(lat, lon):
            return lat, lon
    return None


def bairro_de(endereco):
    partes = [p.strip() for p in (endereco or '').replace('–', ',').split(',')]
    return partes[-1] if partes else ''


def rua_de(endereco):
    partes = [p.strip() for p in (endereco or '').replace('–', ',').split(',')]
    rua = partes[0] if partes else ''
    return ' '.join(rua.split()[:-1]) if rua and rua.split()[-1].isdigit() else rua


def completar(arquivo, registros_por_nome):
    caminho = os.path.join(RAIZ, 'data', 'geografia', arquivo)
    gj = json.load(open(caminho))
    faltam = gj['meta'].get('sem_coordenada', [])
    novas = []
    restantes = []
    for nome in faltam:
        reg = registros_por_nome.get(nome)
        if reg is None:
            restantes.append(nome)
            continue
        end = reg.get('endereco') or ''
        tentativas = [
            (f"{rua_de(end)}, Guaratinguetá, SP, Brasil", nominatim, 'rua (Nominatim/OpenStreetMap)'),
            (f"{nome}, Guaratinguetá, SP", photon, 'nome do equipamento (Photon/OpenStreetMap)'),
            (f"{bairro_de(end)}, Guaratinguetá, SP", photon, 'bairro, centróide aproximado (Photon/OpenStreetMap)'),
        ]
        achou = None
        for consulta, func, precisao in tentativas:
            try:
                r = func(consulta)
            except Exception:
                r = None
            time.sleep(1.1)
            if r:
                achou = (r, precisao)
                break
        if not achou:
            restantes.append(nome)
            continue
        (lat, lon), precisao = achou
        props = {k: reg.get(k) for k in ('nome', 'tipo', 'codigo_cnes', 'rede', 'etapas', 'matriculas')
                 if reg.get(k) is not None}
        props['endereco'] = end
        props['geocodificacao'] = 'Segunda passada, precisão de ' + precisao
        novas.append({'type': 'Feature',
                      'geometry': {'type': 'Point', 'coordinates': [lon, lat]},
                      'properties': props})
    gj['features'].extend(novas)
    gj['meta']['geocodificados'] = len(gj['features'])
    gj['meta']['sem_coordenada'] = restantes
    gj['meta']['metodo'] += ' Segunda passada (rua sem número, nome ou centróide de bairro, sempre declarado por ponto) para parte dos registros.'
    with open(caminho, 'w') as f:
        json.dump(gj, f, ensure_ascii=False, indent=1)
    print(arquivo, '+', len(novas), 'restantes:', restantes)


def main():
    ind = json.load(open(os.path.join(RAIZ, 'data', 'indicadores.json')))
    completar('equipamentos-saude.geojson',
              {r['nome']: r for r in ind['temas']['saude']['registros']})
    completar('escolas-municipais.geojson',
              {r['nome']: r for r in ind['temas']['educacao']['registros']})


if __name__ == '__main__':
    main()
