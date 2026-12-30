#!/usr/bin/env python3
"""Coletor mensal (cron dia 12; execução real pode atrasar horas pelo
schedule do GitHub): Siconfi/Tesouro — RREO bimestral, RGF
quadrimestral e DCA anual das finanças municipais. Isolamento por
fonte, merge idempotente, status em data/status.json, snapshots
(incluindo data/financas.json, gerado do histórico Siconfi/BCB/IBGE)
e índice regenerados ao fim. Sai 0 mesmo com fonte/snapshot falhando:
a falha fica no log/status e o commit do resto acontece."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import barragens  # noqa: E402
import mobilidade  # noqa: E402
import inpe  # noqa: E402
import internet  # noqa: E402
import saneamento  # noqa: E402
import siconfi  # noqa: E402
from comum import RAIZ, Status, executar_fontes  # noqa: E402


def _rodar(script):
    """Snapshot/índice falhando não derruba a rodada nem o commit do
    resto (v1.6): loga o código e segue; exit 0 se a coleta rodou."""
    resultado = subprocess.run(
        [sys.executable, os.path.join(RAIZ, 'scripts', script)])
    if resultado.returncode != 0:
        print(f'[aviso] {script} saiu com código '
              f'{resultado.returncode}; rodada segue para o commit '
              f'do resto.', flush=True)
    return resultado.returncode


def main():
    status = Status()
    executar_fontes([
        ('siconfi', siconfi.coletar_siconfi),
        ('mobilidade', lambda: mobilidade.main()),
        ('saneamento', lambda: saneamento.main()),
        ('barragens', lambda: barragens.main()),
        ('internet', lambda: internet.main()),
        ('inpe', lambda: inpe.main()),
    ], status, coletor='mensal (cron dia 12)')
    status.gravar()
    # frescor derivado do status recém-gravado, a cada rodada (v1.21.1)
    _rodar('gerar_frescor.py')
    _rodar('gerar_snapshots.py')
    _rodar('gerar_indice_dados.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
