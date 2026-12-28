#!/usr/bin/env python3
"""Coletor Siconfi/Tesouro: finanças municipais de Guaratinguetá.

Finalidade: receita, despesa por função (obras, saúde, educação) e
despesa com pessoal × LRF — tema que a base não tinha.
Entradas: API pública do Tesouro (apidatalake.tesouro.gov.br/ords/
siconfi/tt/, sem login), id_ente=3518404.
Saída: data/historico/siconfi.json + status via executar_fontes
(mensal.py; RREO é bimestral e RGF quadrimestral, coleta mensal basta).
Merge idempotente por (demonstrativo, anexo, exercício, período,
cod_conta, conta, coluna); revisão da fonte substitui o valor.

Escopo de cada rodada: RREO Anexos 01 (balanço orçamentário) e 02
(despesas por função), períodos 1–6 do ano corrente e do anterior;
RGF Anexos 01 (pessoal) e 02 (dívida), quadrimestres 1–3 dos dois
anos; DCA do ano anterior. Período ainda não publicado volta vazio e
é só registrado no detalhe — nunca vira zero. Os itens são guardados
como a fonte publica (conta/coluna/valor), sem os campos repetidos
de identificação (instituição/UF/esfera), que vão uma vez no meta.

Teste offline (sem rede, não toca data/): python3
scripts/coletores/siconfi.py --teste-offline grava um exemplo
sintético rotulado em /tmp. Dado sintético nunca entra no histórico.
"""
import argparse
import json
import os
import sys
import tempfile
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import (VERSAO, agora_brt, agora_iso, baixar_json,  # noqa: E402
                   caminho_historico, gravar_json, merge_dicts, numero)

ID_ENTE = 3518404
BASE = 'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/'
# (endpoint, demonstrativo, anexos, períodos, parâmetros extras)
CONSULTAS = [
    ('rreo', 'RREO', ['RREO-Anexo 01', 'RREO-Anexo 02'], range(1, 7),
     {'co_tipo_demonstrativo': 'RREO'}),
    ('rgf', 'RGF', ['RGF-Anexo 01', 'RGF-Anexo 02'], range(1, 4),
     {'co_tipo_demonstrativo': 'RGF', 'in_periodicidade': 'Q',
      'co_esfera': 'M', 'co_poder': 'E'}),
]


def _buscar_todos(buscar, url):
    """Pagina o ORDS (items/hasMore/offset) até esgotar."""
    itens, offset = [], 0
    while True:
        separador = '&' if '?' in url else '?'
        resposta = buscar(f'{url}{separador}offset={offset}')
        if not isinstance(resposta, dict) or 'items' not in resposta:
            raise ValueError(f'Siconfi: esquema inesperado em {url}')
        lote = resposta['items'] or []
        itens += lote
        if not resposta.get('hasMore') or not lote:
            return itens
        offset += len(lote)


def _normalizar(itens, demonstrativo, ano, periodo, descartados):
    """Valida ente/valor e reduz ao registro canônico guardado."""
    registros = []
    for item in itens:
        if item.get('cod_ibge') not in (ID_ENTE, str(ID_ENTE)):
            descartados[0] += 1
            continue
        valor = numero(item.get('valor'))
        if valor is None or not item.get('cod_conta') \
                or not item.get('coluna') or not item.get('anexo'):
            descartados[0] += 1
            continue
        registros.append({
            'demonstrativo': demonstrativo,
            'exercicio': int(item.get('exercicio') or ano),
            'periodo': item.get('periodo') if item.get('periodo') is not None
                       else periodo,
            'anexo': item['anexo'], 'coluna': item['coluna'],
            'cod_conta': item['cod_conta'], 'conta': item.get('conta'),
            'valor': valor})
    return registros


def coletar_siconfi(destino=None, buscar=None, ano=None):
    """buscar(url) -> objeto JSON (injetável p/ teste offline)."""
    buscar = buscar or baixar_json
    destino = destino or caminho_historico('siconfi.json')
    ano = ano or agora_brt().year
    if os.path.exists(destino):
        with open(destino, encoding='utf-8') as f:
            hist = json.load(f)
    else:
        hist = {'registros': []}
    descartados = [0]
    coletados, vazios = [], []
    for endpoint, demonstrativo, anexos, periodos, extras in CONSULTAS:
        for exercicio in (ano - 1, ano):
            for anexo in anexos:
                for periodo in periodos:
                    q = urllib.parse.urlencode({
                        'an_exercicio': exercicio, 'nr_periodo': periodo,
                        'no_anexo': anexo, 'id_ente': ID_ENTE, **extras})
                    itens = _buscar_todos(buscar, f'{BASE}{endpoint}?{q}')
                    if not itens:
                        vazios.append(f'{demonstrativo} {exercicio}/'
                                      f'p{periodo} {anexo[-2:]}')
                        continue
                    coletados += _normalizar(itens, demonstrativo,
                                             exercicio, periodo, descartados)
    # DCA (declaração anual) do ano anterior
    q = urllib.parse.urlencode({'an_exercicio': ano - 1, 'id_ente': ID_ENTE})
    itens_dca = _buscar_todos(buscar, f'{BASE}dca?{q}')
    if itens_dca:
        coletados += _normalizar(itens_dca, 'DCA', ano - 1, None, descartados)
    else:
        vazios.append(f'DCA {ano - 1}')
    if not coletados:
        raise ValueError('Siconfi: nenhuma consulta devolveu item válido '
                         f'para id_ente={ID_ENTE}')
    hist['registros'], novos, atualizados = merge_dicts(
        hist['registros'], coletados,
        # conta entra na chave: no DCA o cod_conta é genérico
        # (ex. TotalDespesas) e quem distingue a linha é a conta/função
        lambda r: (r['demonstrativo'], r['anexo'], r['exercicio'],
                   str(r['periodo']), r['cod_conta'], r['conta'],
                   r['coluna']))
    hist['registros'].sort(key=lambda r: (r['demonstrativo'], r['exercicio'],
                                          str(r['periodo']), r['anexo'],
                                          r['cod_conta'], r['conta'] or '',
                                          r['coluna']))
    hist['meta'] = {
        'fonte': 'Tesouro Nacional, Siconfi (apidatalake.tesouro.gov.br), '
                 f'id_ente={ID_ENTE} (Prefeitura Municipal de '
                 'Guaratinguetá - SP)',
        'unidades': 'valores em R$ como publicados; colunas de % são %',
        'notas': 'RREO bimestral (Anexo 01 balanço orçamentário, Anexo 02 '
                 'despesa por função), RGF quadrimestral (Anexo 01 pessoal, '
                 'Anexo 02 dívida) e DCA anual. Período não publicado é '
                 'ausência, nunca zero. Valores são os declarados pelo '
                 f'ente ao Tesouro. Coletado com a ferramenta {VERSAO}.',
        'atualizado_em': agora_iso()}
    gravar_json(destino, hist)
    periodos_ok = sorted({f"{r['demonstrativo']} {r['exercicio']}/"
                          f"{'p' + str(r['periodo']) if r['periodo'] else 'anual'}"
                          for r in coletados})
    return {'detalhe': 'Siconfi ' + ', '.join(periodos_ok)
                       + (f'; ainda vazios: {len(vazios)} consultas'
                          if vazios else ''),
            'novos': novos, 'atualizados': atualizados,
            'descartados': descartados[0]}


def _teste_offline():
    """Exemplo sintético rotulado, gravado só em /tmp (nunca em data/)."""
    def buscar_falso(url):
        if 'rreo' in url and 'nr_periodo=1' in url:
            return {'items': [{'exercicio': 2025, 'periodo': 1,
                               'cod_ibge': ID_ENTE, 'anexo': 'RREO-Anexo 01',
                               'coluna': 'Até o Bimestre (c)',
                               'cod_conta': 'ExemploSintetico',
                               'conta': 'EXEMPLO SINTÉTICO DE TESTE',
                               'valor': 123.45}],
                    'hasMore': False}
        return {'items': [], 'hasMore': False}
    destino = os.path.join(tempfile.mkdtemp(), 'siconfi-teste-offline.json')
    resultado = coletar_siconfi(destino=destino, buscar=buscar_falso, ano=2026)
    print('TESTE OFFLINE (dado sintético, só em /tmp):', resultado)
    print('arquivo de teste:', destino)
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--teste-offline', action='store_true',
                    help='roda com exemplo sintético em /tmp, sem rede')
    args = ap.parse_args()
    sys.exit(_teste_offline() if args.teste_offline else
             print(coletar_siconfi()) or 0)
