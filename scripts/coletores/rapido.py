#!/usr/bin/env python3
"""Coletor rápido (cron horário; execução real a cada 4–7 h pelo
atraso do schedule do GitHub): INMET avisos, CEMADEN alertas/acumulados e
Open-Meteo previsão. Isolamento por fonte, status em data/status.json,
snapshots regenerados ao fim. Sai 0 mesmo com fonte/snapshot falhando
(a falha fica no status e vira issue após 3 seguidas); histórico
ausente/ilegível recria esqueleto com log e segue (v1.6)."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontes  # noqa: E402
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
        ('inmet_avisos', fontes.coletar_inmet_avisos),
        ('cemaden', fontes.coletar_cemaden),
        ('openmeteo', fontes.coletar_openmeteo),
    ], status, coletor='rápido (cron horário, real 4–7 h)')
    status.gravar()
    # snapshots derivados (alertas/cemaden mudam com a coleta rápida)
    _rodar('gerar_snapshots.py')
    # índice da página "Baixar dados brutos" (tamanhos e datas mudam)
    _rodar('gerar_indice_dados.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
