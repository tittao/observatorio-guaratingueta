#!/usr/bin/env python3
"""Bateria de perguntas de ouro da IA (v1.16 Beta).

Duas camadas:
1. Local e obrigatória: confere que o registro canônico
   (data/canonico.json) contém os valores esperados. Se isto falhar, a
   publicação não deve sair.
2. Ao vivo e informativa: pergunta ao Worker publicado e confere se a
   resposta contém os valores canônicos. Enquanto o Worker novo não for
   colado na Cloudflare por Titão, esta camada pode falhar contra o
   Worker antigo: o relatório diz isso com todas as letras, sem
   maquiar.

Uso: python3 scripts/teste_ia_ouro.py [--vivo]
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OURO = [
    ('populacao_residente_censo_2022', 118044, 'Quantos moradores Guaratinguetá tem segundo o Censo 2022?'),
    ('composicao_branca', 76371, 'Quantas pessoas brancas vivem em Guaratinguetá segundo o Censo 2022?'),
    ('composicao_negra', 41211, 'Qual é a população negra de Guaratinguetá no Censo 2022?'),
    ('esgoto_rede_resp_negro', 86.88, 'Qual o percentual de domicílios com responsável negro ligados à rede de esgoto?'),
    ('esgoto_rede_resp_branco', 90.12, 'Qual o percentual de domicílios com responsável branco ligados à rede de esgoto?'),
    ('analfabetismo_15mais_negros', 2.75, 'Qual a taxa de analfabetismo da população negra de Guaratinguetá?'),
    ('setores_censitarios_definitivos', 251, 'Quantos setores censitários tem Guaratinguetá na malha definitiva do Censo 2022?'),
]


def camada_local():
    with open(os.path.join(RAIZ, 'data', 'canonico.json'), encoding='utf-8') as f:
        can = {v['id']: v['valor'] for v in json.load(f)['valores']}
    falhas = []
    for id_, esperado, _ in OURO:
        obtido = can.get(id_)
        if obtido != esperado:
            falhas.append((id_, esperado, obtido))
    return falhas


def camada_vivo():
    import urllib.request
    url = 'https://observatorio-ia.cristofersonfontes.workers.dev'
    resultados = []
    for id_, esperado, pergunta in OURO[:3]:
        corpo = json.dumps({'pergunta': pergunta}).encode()
        req = urllib.request.Request(url, data=corpo, method='POST', headers={
            'Content-Type': 'application/json',
            'Origin': 'https://tittao.github.io'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                resp = json.loads(r.read().decode())
            texto = resp.get('resposta') or resp.get('texto') or json.dumps(resp, ensure_ascii=False)
            esperado_txt = format(esperado, ',.0f').replace(',', 'X').replace('.', ',').replace('X', '.')
            resultados.append((id_, esperado_txt in texto or str(esperado) in texto, texto[:200]))
        except Exception as e:
            resultados.append((id_, False, 'erro: ' + str(e)))
    return resultados


if __name__ == '__main__':
    falhas = camada_local()
    if falhas:
        print('CAMADA LOCAL: FALHOU')
        for f in falhas:
            print(' ', f)
        sys.exit(1)
    print('CAMADA LOCAL: OK,', len(OURO), 'valores canônicos conferem.')
    if '--vivo' in sys.argv:
        for id_, ok, trecho in camada_vivo():
            print('VIVO', id_, 'OK' if ok else 'DIVERGE', '|', trecho.replace('\n', ' ')[:160])
        print('Nota: divergência ao vivo com o Worker antigo ainda publicado é esperada; '
              'o Worker novo (worker/worker.js) precisa ser colado na Cloudflare por Titão.')
