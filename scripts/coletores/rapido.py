#!/usr/bin/env python3
"""Coletor rápido (cron horário; execução real a cada 4–7 h pelo
atraso do schedule do GitHub): INMET avisos, CEMADEN alertas/acumulados e
Open-Meteo previsão. Isolamento por fonte, status em data/status.json,
snapshots regenerados ao fim. Sai 0 mesmo com fonte falhando (a falha
fica no status e vira issue após 3 seguidas); só falha de verdade se o
histórico estiver ilegível."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontes  # noqa: E402
from comum import RAIZ, Status, executar_fontes  # noqa: E402


def main():
    status = Status()
    executar_fontes([
        ('inmet_avisos', fontes.coletar_inmet_avisos),
        ('cemaden', fontes.coletar_cemaden),
        ('openmeteo', fontes.coletar_openmeteo),
    ], status, coletor='rápido (cron horário, real 4–7 h)')
    status.gravar()
    # snapshots derivados (alertas/cemaden mudam com a coleta rápida)
    subprocess.run([sys.executable,
                    os.path.join(RAIZ, 'scripts', 'gerar_snapshots.py')],
                   check=True)
    # índice da página "Baixar dados brutos" (tamanhos e datas mudam)
    subprocess.run([sys.executable,
                    os.path.join(RAIZ, 'scripts', 'gerar_indice_dados.py')],
                   check=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
