#!/usr/bin/env python3
"""Coletor mensal (cron dia 12; execução real pode atrasar horas pelo
schedule do GitHub): Siconfi/Tesouro — RREO bimestral, RGF
quadrimestral e DCA anual das finanças municipais. Isolamento por
fonte, merge idempotente, status em data/status.json, snapshots e
índice regenerados ao fim. Sai 0 mesmo com fonte falhando."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import siconfi  # noqa: E402
from comum import RAIZ, Status, executar_fontes  # noqa: E402


def main():
    status = Status()
    executar_fontes([
        ('siconfi', siconfi.coletar_siconfi),
    ], status, coletor='mensal (cron dia 12)')
    status.gravar()
    subprocess.run([sys.executable,
                    os.path.join(RAIZ, 'scripts', 'gerar_snapshots.py')],
                   check=True)
    subprocess.run([sys.executable,
                    os.path.join(RAIZ, 'scripts', 'gerar_indice_dados.py')],
                   check=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
