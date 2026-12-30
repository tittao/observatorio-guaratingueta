#!/usr/bin/env python3
"""Coletor rápido (cron horário; execução real a cada 4–7 h pelo
atraso do schedule do GitHub): ANA janela de 14 dias até ontem (chuva,
Paraíba e Piagui), INMET avisos, CEMADEN alertas/acumulados e
Open-Meteo previsão. Isolamento por fonte, status em data/status.json,
frescor e snapshots regenerados ao fim. Sai 0 mesmo com fonte/snapshot
falhando (a falha fica no status e vira issue após 3 seguidas);
histórico ausente/ilegível recria esqueleto com log e segue (v1.6).

ANA na coleta rápida (v1.21.1, 30/12/2026): a mesma função do coletor
diário (fontes.coletar_ana), com a mesma janela terminando ontem, só
dias fechados, vazio nunca tratado como zero e merge idempotente por
qualidade (número de leituras) nos históricos chuva-ana e rios-ana.
Com isso o dia anterior fecha logo na primeira rodada da manhã, sem
depender da agenda do coletor diário, que segue rodando como rede de
segurança com a janela completa. Os dois coletores dividem o mesmo
grupo de concorrência no GitHub Actions e nunca rodam ao mesmo tempo;
se a rápida e a diária gravarem o mesmo dia, vence a linha com mais
leituras, sem duplicar registro."""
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
        ('ana', fontes.coletar_ana),
        ('inmet_avisos', fontes.coletar_inmet_avisos),
        ('cemaden', fontes.coletar_cemaden),
        ('openmeteo', fontes.coletar_openmeteo),
    ], status, coletor='rápido (cron horário, real 4–7 h)')
    status.gravar()
    # frescor derivado do status recém-gravado, a cada rodada (v1.21.1)
    _rodar('gerar_frescor.py')
    # snapshots derivados (alertas/cemaden mudam com a coleta rápida)
    _rodar('gerar_snapshots.py')
    # índice da página "Baixar dados brutos" (tamanhos e datas mudam)
    _rodar('gerar_indice_dados.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
