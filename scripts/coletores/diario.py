#!/usr/bin/env python3
"""Coletor diário (cron 05h40 BRT; execução real ~12h40 BRT pelo
atraso do schedule do GitHub): ANA 58204000/58212150 janela 14 dias,
SIBH Mottas/Rio Comprido, ONS diário (4 reservatórios), CPTEC, previsão
INMET, CETESB ar, INPE focos, ERA5, ONI, SAEG mensal (quando há mês novo),
BCB IPCA/Selic e fechamento do diário CEMADEN derivado das
janelas acc24h/48h/72h/96h dos acumulados correntes.
Isolamento por fonte, merge idempotente, status em data/status.json,
snapshots regenerados ao fim (incluindo data/financas.json, que anda
com o BCB diário). Sai 0 mesmo com fonte/snapshot falhando: a falha
fica no log/status e o commit do resto acontece.

Desde a v1.21.1 (30/12/2026) a ANA também é coletada pela coleta
rápida, que fecha o dia anterior logo de manhã; este coletor diário
segue como rede de segurança da ANA, com a mesma janela de 14 dias e
merge idempotente, e regenera o frescor (scripts/gerar_frescor.py) a
partir do status desta rodada, como os demais coletores."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bcb  # noqa: E402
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
        ('bcb', bcb.coletar_bcb),
        ('cemaden_diario', fontes.derivar_cemaden_diario),
    ], status, coletor='diário (cron 05h40 BRT, real ~12h40)')
    status.gravar()
    # frescor derivado do status recém-gravado, a cada rodada (v1.21.1)
    _rodar('gerar_frescor.py')
    _rodar('gerar_snapshots.py')
    # índice da página "Baixar dados brutos" (tamanhos e datas mudam)
    _rodar('gerar_indice_dados.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
