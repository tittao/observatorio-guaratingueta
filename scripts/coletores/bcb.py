#!/usr/bin/env python3
"""Coletor BCB/SGS: IPCA mensal (série 433) e meta Selic (série 432).

Finalidade: deflator para corrigir valores históricos (obras, PIB,
orçamento) e contexto de juros. IPCA é nacional, não municipal — entra
como índice de correção, nunca como "inflação de Guaratinguetá".
Entradas: API pública do Banco Central (api.bcb.gov.br, sem chave).
Saída: data/historico/bcb.json + status via executar_fontes (diario.py).
Merge idempotente por data; validação de faixa antes de gravar.

Janelas: IPCA desde jan/2010 (mensal, uma chamada); Selic diária desde
jan/2015 em blocos de 5 anos (a API recusa janela diária longa com
HTTP 406). A cada rodada a janela inteira é relida e mesclada — revisão
da fonte substitui o valor, rodada sem novidade não muda o arquivo.

Teste offline (sem rede, não toca data/): python3 scripts/coletores/bcb.py
--teste-offline grava um exemplo sintético rotulado em /tmp e imprime o
resultado. Dado sintético nunca entra no histórico real.
"""
import argparse
import json
import os
import sys
import tempfile
import urllib.parse
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import (VERSAO, agora_brt, agora_iso, arredondar, baixar_json,  # noqa: E402
                   caminho_historico, dentro, gravar_json, merge_linhas,
                   numero)

SERIES = {
    'ipca': {'codigo': 433, 'nome': 'IPCA — variação mensal',
             'unidade': '% ao mês', 'faixa': (-2, 5), 'inicio': date(2010, 1, 1)},
    'selic_meta': {'codigo': 432, 'nome': 'Meta Selic definida pelo Copom',
                   'unidade': '% ao ano', 'faixa': (0, 30),
                   'inicio': date(2015, 1, 1)},
}


def _url(codigo, ini, fim):
    q = urllib.parse.urlencode({
        'formato': 'json',
        'dataInicial': ini.strftime('%d/%m/%Y'),
        'dataFinal': fim.strftime('%d/%m/%Y')})
    return f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?{q}'


def _janelas(inicio, fim, anos_bloco=5):
    """Blocos de até `anos_bloco` anos (limite prático da API p/ diária)."""
    ini = inicio
    while ini <= fim:
        bloco_fim = min(date(ini.year + anos_bloco, 1, 1).fromordinal(
            date(ini.year + anos_bloco, 1, 1).toordinal() - 1), fim)
        yield ini, bloco_fim
        ini = date.fromordinal(bloco_fim.toordinal() + 1)


def _parse_resposta(resposta, faixa):
    """[{data: dd/mm/aaaa, valor: str}] -> ([[iso, valor]], descartados)."""
    if not isinstance(resposta, list):
        raise ValueError('BCB: resposta não é lista')
    linhas, descartados = [], 0
    for item in resposta:
        try:
            dd, mm, aa = str(item['data']).split('/')
            dia = date(int(aa), int(mm), int(dd)).isoformat()
        except Exception:
            descartados += 1
            continue
        valor = numero(item.get('valor'))
        if valor is None or not dentro(valor, *faixa):
            descartados += 1
            continue
        linhas.append([dia, arredondar(valor, 4)])
    return linhas, descartados


def _ipca_acumulado_12m(dados_ipca):
    """Derivado determinístico do IPCA mensal: acumulado de 12 meses (%)."""
    acumulado = []
    for i in range(11, len(dados_ipca)):
        fator = 1.0
        for _dia, valor in dados_ipca[i - 11:i + 1]:
            fator *= 1 + valor / 100
        acumulado.append([dados_ipca[i][0], arredondar((fator - 1) * 100, 2)])
    return acumulado


def coletar_bcb(destino=None, buscar=None):
    """buscar(url) -> objeto JSON (injetável p/ teste offline)."""
    buscar = buscar or baixar_json
    destino = destino or caminho_historico('bcb.json')
    hoje = agora_brt().date()
    if os.path.exists(destino):
        with open(destino, encoding='utf-8') as f:
            hist = json.load(f)
    else:
        hist = {'series': {}}
    novos = atualizados = descartados = 0
    detalhes = []
    for chave, cfg in SERIES.items():
        linhas = []
        for ini, fim in _janelas(cfg['inicio'], hoje):
            resposta = buscar(_url(cfg['codigo'], ini, fim))
            bloco, desc = _parse_resposta(resposta, cfg['faixa'])
            linhas += bloco
            descartados += desc
        if not linhas:
            raise ValueError(f"BCB {chave} (SGS {cfg['codigo']}): nenhuma "
                             f'linha válida na janela')
        serie = hist['series'].setdefault(chave, {'dados': []})
        serie.update({'codigo_sgs': cfg['codigo'], 'nome': cfg['nome'],
                      'unidade': cfg['unidade'],
                      'colunas': ['data', 'valor']})
        serie['dados'], n, a = merge_linhas(
            serie['dados'], linhas, lambda l: l[0])
        novos += n
        atualizados += a
        detalhes.append(f"{chave} até {serie['dados'][-1][0]} "
                        f"({serie['dados'][-1][1]})")
    hist['meta'] = {
        'fonte': 'Banco Central do Brasil, SGS (api.bcb.gov.br): IPCA '
                 'série 433, meta Selic série 432',
        'unidades': 'IPCA em % ao mês; Selic meta em % ao ano',
        'notas': 'IPCA é índice nacional usado como deflator de valores '
                 'históricos, não inflação municipal. ipca_acumulado_12m '
                 'é derivado determinístico dos 12 meses do IPCA. '
                 f'Coletado com a ferramenta {VERSAO}.',
        'atualizado_em': agora_iso()}
    hist['ipca_acumulado_12m'] = {
        'unidade': '% em 12 meses (derivado do IPCA mensal)',
        'colunas': ['data', 'valor'],
        'dados': _ipca_acumulado_12m(hist['series']['ipca']['dados'])}
    gravar_json(destino, hist)
    return {'detalhe': 'BCB ' + '; '.join(detalhes),
            'novos': novos, 'atualizados': atualizados,
            'descartados': descartados}


def _teste_offline():
    """Exemplo sintético rotulado, gravado só em /tmp (nunca em data/)."""
    def buscar_falso(url):
        if 'sgs.433' in url:
            return [{'data': f'01/{m:02d}/2025', 'valor': '0.50'}
                    for m in range(1, 13)]
        return [{'data': '02/01/2025', 'valor': '12.25'},
                {'data': '03/01/2025', 'valor': '12.25'}]
    destino = os.path.join(tempfile.mkdtemp(), 'bcb-teste-offline.json')
    resultado = coletar_bcb(destino=destino, buscar=buscar_falso)
    with open(destino, encoding='utf-8') as f:
        gravado = json.load(f)
    print('TESTE OFFLINE (dado sintético, só em /tmp):', resultado)
    print('ipca 12m derivado:', gravado['ipca_acumulado_12m']['dados'])
    print('arquivo de teste:', destino)
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--teste-offline', action='store_true',
                    help='roda com exemplo sintético em /tmp, sem rede')
    args = ap.parse_args()
    sys.exit(_teste_offline() if args.teste_offline else
             print(coletar_bcb()) or 0)
