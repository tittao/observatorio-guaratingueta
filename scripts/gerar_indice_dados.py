#!/usr/bin/env python3
"""Gera data/indice-dados.json: catálogo dos arquivos baixáveis da base.

Finalidade: alimentar a página "Baixar dados brutos" com nome, tamanho,
formato, data de modificação e licença de cada arquivo em data/.
Entradas: a árvore data/ do repositório.
Saídas: data/indice-dados.json (o próprio índice fica fora da lista).

Rodado pelos coletores ao fim de cada coleta e à mão quando um arquivo
novo entra na base: python3 scripts/gerar_indice_dados.py
"""
import json
import os
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RAIZ, 'data')
BRT = timezone(timedelta(hours=-3))

# Descrição leiga por pasta; arquivo sem descrição própria usa a da pasta.
DESCRICOES = {
    '': 'Snapshot pronto para leitura (o que as telas mostram).',
    'historico': 'Histórico canônico: série completa guardada, base dos snapshots.',
    'geografia': 'Camada de mapa (GeoJSON), simplificada para a web.',
    'meteorologia': 'Previsão e avisos recentes guardados pelo coletor.',
}
LICENCA = ('Ferramenta sob licença MIT; dados das fontes públicas citadas '
           'em Metodologia e Fontes — cite a fonte original ao reutilizar.')


def main():
    arquivos = []
    for pasta, _subpastas, nomes in os.walk(DATA):
        for nome in sorted(nomes):
            if nome == 'indice-dados.json' or nome.endswith('.tmp'):
                continue
            caminho = os.path.join(pasta, nome)
            relativo = os.path.relpath(caminho, RAIZ).replace(os.sep, '/')
            subpasta = os.path.relpath(pasta, DATA).replace(os.sep, '/')
            if subpasta == '.':
                subpasta = ''
            stat = os.stat(caminho)
            arquivos.append({
                'caminho': relativo,
                'grupo': subpasta or 'snapshots',
                'descricao': DESCRICOES.get(subpasta, DESCRICOES['']),
                'formato': os.path.splitext(nome)[1].lstrip('.').upper() or '—',
                'bytes': stat.st_size,
                'modificado_em': datetime.fromtimestamp(
                    stat.st_mtime, BRT).isoformat(timespec='seconds'),
                'licenca': LICENCA,
            })
    arquivos.sort(key=lambda a: (a['grupo'], a['caminho']))
    indice = {
        'gerado_em': datetime.now(BRT).isoformat(timespec='seconds'),
        'total_arquivos': len(arquivos),
        'total_bytes': sum(a['bytes'] for a in arquivos),
        'arquivos': arquivos,
    }
    destino = os.path.join(DATA, 'indice-dados.json')
    with open(destino, 'w', encoding='utf-8') as f:
        json.dump(indice, f, ensure_ascii=False, separators=(',', ':'))
    print(f'indice-dados.json: {len(arquivos)} arquivos, '
          f'{indice["total_bytes"]} bytes')


if __name__ == '__main__':
    main()
