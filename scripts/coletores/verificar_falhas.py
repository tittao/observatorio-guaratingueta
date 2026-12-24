#!/usr/bin/env python3
"""Imprime as fontes com >= N falhas seguidas (padrão 3) a partir de
data/status.json, uma por linha. Saída vazia = nenhuma. O workflow usa
isso para abrir issue automática uma única vez por fonte."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import DATA  # noqa: E402


def main():
    limite = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    caminho = os.path.join(DATA, 'status.json')
    if not os.path.exists(caminho):
        return 0
    with open(caminho, encoding='utf-8') as f:
        status = json.load(f)
    for fonte, info in sorted(status.get('fontes', {}).items()):
        if info.get('falhas_seguidas', 0) >= limite:
            print(f"{fonte}: {info['falhas_seguidas']} falhas seguidas; "
                  f"última coleta OK: {info.get('ultima_coleta_ok')}; "
                  f"erro: {info.get('erro')}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
