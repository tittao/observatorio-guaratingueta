#!/usr/bin/env python3
"""Regenera data/frescor.json do data/status.json do próprio
repositório. Roda ao fim de cada rodada dos coletores (rápido, diário
e mensal), depois de o status ser gravado, para o frescor publicado
nunca ficar atrás do status real (v1.21.1, correção do episódio de
29/12/2026: o zip da v1.21 levou um frescor gerado localmente do
status congelado de 23/12 e regrediu o site).

Entradas: data/status.json (ou o caminho dado em --status).
Saídas: data/frescor.json (ou o caminho dado em --saida), no mesmo
formato indentado que o gerar_canonico.py gravava.

Uso:
  python3 scripts/gerar_frescor.py
  python3 scripts/gerar_frescor.py --status OUTRO/status.json \
      --saida OUTRO/frescor.json

Status ilegível ou ausente: sai com código 1 sem gravar nada, e o
frescor anterior permanece (nos coletores, quem chama trata a falha
como aviso e a rodada segue). Somente biblioteca padrão.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frescor import montar_frescor  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--status', default=os.path.join(RAIZ, 'data', 'status.json'),
                    help='caminho do status.json de entrada')
    ap.add_argument('--saida', default=os.path.join(RAIZ, 'data', 'frescor.json'),
                    help='caminho do frescor.json de saída')
    a = ap.parse_args()
    try:
        with open(a.status, encoding='utf-8') as f:
            status = json.load(f)
    except Exception as e:
        print(f'[frescor] status ilegível em {a.status}: '
              f'{type(e).__name__}: {e}. Nada gravado.', flush=True)
        return 1
    agora = datetime.now(timezone(timedelta(hours=-3))).isoformat(timespec='seconds')
    frescor = montar_frescor(status, agora)
    with open(a.saida, 'w', encoding='utf-8') as f:
        json.dump(frescor, f, ensure_ascii=False, indent=1)
    print(f'[frescor] {len(frescor["fontes"])} fontes de {a.status} '
          f'para {a.saida}', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
