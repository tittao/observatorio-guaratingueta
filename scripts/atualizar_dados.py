#!/usr/bin/env python3
"""Atualiza os snapshots meteorológicos do Observatório de Guaratinguetá.

Fontes: Open-Meteo Forecast e avisos ativos do INMET filtrados para o
município (geocode 3518404). Somente biblioteca padrão. Cada arquivo só é
gravado depois de validação de esquema; em erro, o arquivo anterior é
mantido intacto e o processo termina com código diferente de zero.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESTINO = os.path.join(RAIZ, 'data', 'meteorologia')
LAT, LON = -22.8167, -45.1928
GEOCODE = 3518404


def baixar_json(url, tentativas=3):
    """Baixa JSON com retentativas e backoff exponencial."""
    ultimo_erro = None
    for i in range(tentativas):
        try:
            req = urllib.request.Request(
                url, headers={'User-Agent': 'observatorio-guaratingueta/0.1'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # rede, HTTP ou JSON inválido: tenta de novo
            ultimo_erro = e
            if i < tentativas - 1:
                time.sleep(2 ** i * 2)
    raise RuntimeError(f'falha ao baixar {url}: {ultimo_erro}')


def gravar_validado(nome, objeto, chaves_obrigatorias):
    """Valida o esquema mínimo e grava de forma atômica."""
    if not isinstance(objeto, dict):
        raise ValueError(f'{nome}: objeto não é um dicionário')
    faltando = [c for c in chaves_obrigatorias if c not in objeto]
    if faltando:
        raise ValueError(f'{nome}: chaves ausentes {faltando}')
    caminho = os.path.join(DESTINO, nome)
    temporario = caminho + '.tmp'
    with open(temporario, 'w', encoding='utf-8') as f:
        json.dump(objeto, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(temporario, caminho)
    print(f'gravado {nome} ({os.path.getsize(caminho)} bytes)')


def previsao_open_meteo():
    """Snapshot da previsão (atual, horária e diária de 7 dias)."""
    params = urllib.parse.urlencode({
        'latitude': LAT, 'longitude': LON, 'timezone': 'America/Sao_Paulo',
        'current': 'temperature_2m,relative_humidity_2m,apparent_temperature,'
                   'precipitation,weather_code,wind_speed_10m,wind_gusts_10m',
        'hourly': 'temperature_2m,precipitation,precipitation_probability,weather_code',
        'daily': 'weather_code,temperature_2m_max,temperature_2m_min,'
                 'precipitation_sum,precipitation_probability_max,uv_index_max,'
                 'sunrise,sunset',
        'forecast_days': '7', 'past_days': '2',
    })
    dados = baixar_json(f'https://api.open-meteo.com/v1/forecast?{params}')
    for chave in ('current', 'hourly', 'daily'):
        if chave not in dados:
            raise ValueError(f'Open-Meteo sem a chave {chave}')
    return dados


def avisos_inmet():
    """Avisos ativos do INMET que abrangem Guaratinguetá."""
    dados = baixar_json('https://apiprevmet3.inmet.gov.br/avisos/ativos')
    avisos = []
    for grupo in ('hoje', 'futuro'):
        for aviso in dados.get(grupo, []) or []:
            geocodes = aviso.get('geocodes') or []
            if isinstance(geocodes, str):
                geocodes = geocodes.split(',')
            if str(GEOCODE) in [str(g).strip() for g in geocodes]:
                avisos.append({
                    'descricao': aviso.get('descricao'),
                    'severidade': aviso.get('severidade'),
                    'inicio': aviso.get('data_inicio') or aviso.get('inicio'),
                    'fim': aviso.get('data_fim') or aviso.get('fim'),
                    'riscos': aviso.get('riscos'),
                    'instrucoes': aviso.get('instrucoes'),
                })
    return avisos


def main():
    os.makedirs(DESTINO, exist_ok=True)
    agora = datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')
    erros = []

    try:
        previsao = previsao_open_meteo()
        gravar_validado('guaratingueta-hoje.json',
                        {'gerado_em': agora, 'fonte': 'Open-Meteo Forecast (CC BY 4.0)',
                         'previsao': previsao},
                        ['gerado_em', 'previsao'])
        historico = {'gerado_em': agora,
                     'dias': [{'data': d, 'chuva_mm': p,
                               'temp_max': tmax, 'temp_min': tmin}
                              for d, p, tmax, tmin in zip(
                                  previsao['daily']['time'],
                                  previsao['daily']['precipitation_sum'],
                                  previsao['daily']['temperature_2m_max'],
                                  previsao['daily']['temperature_2m_min'])]}
        gravar_validado('historico-recente.json', historico, ['gerado_em', 'dias'])
    except Exception as e:
        erros.append(f'Open-Meteo: {e}')

    try:
        avisos = avisos_inmet()
        gravar_validado('avisos-inmet.json',
                        {'gerado_em': agora, 'geocode': GEOCODE, 'avisos': avisos},
                        ['gerado_em', 'avisos'])
    except Exception as e:
        erros.append(f'INMET: {e}')

    if erros:
        print('ERROS (arquivos anteriores mantidos):', '; '.join(erros), file=sys.stderr)
        return 1
    gravar_validado('status-atualizacao.json',
                    {'ultima_atualizacao': agora,
                     'janelas_brt': ['06:00', '11:00', '16:00']},
                    ['ultima_atualizacao'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
