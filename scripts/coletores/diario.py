#!/usr/bin/env python3
"""Coletor diário (05h40 BRT): ANA 58204000/58212150 janela 14 dias,
SIBH Mottas/Rio Comprido, ONS diário (4 reservatórios), CPTEC, previsão
INMET, CETESB ar, INPE focos, ERA5, ONI, SAEG mensal (quando há mês novo)
e fechamento do diário CEMADEN derivado dos acc1h horários.
Isolamento por fonte, merge idempotente, status em data/status.json,
snapshots regenerados ao fim. Sai 0 mesmo com fonte falhando."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontes  # noqa: E402
from comum import RAIZ, Status, executar_fontes  # noqa: E402


def main():
    status = Status()
    executar_fontes([
        ('ana', fontes.coletar_ana),
        ('sibh', fontes.coletar_sibh),
        ('ons', fontes.coletar_ons),
        ('cptec', fontes.coletar_cptec),
        ('previsao_inmet', fontes.coletar_previsao_inmet),
        ('cetesb_ar', fontes.coletar_cetesb),
        ('inpe_focos', fontes.coletar_inpe),
        ('era5', fontes.coletar_era5),
        ('oni', fontes.coletar_oni),
        ('saeg', fontes.coletar_saeg),
        ('cemaden_diario', fontes.derivar_cemaden_diario),
    ], status, coletor='diário (05h40)')
    status.gravar()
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
