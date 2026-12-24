#!/usr/bin/env python3
"""Compatibilidade: a coleta meteorológica virou o coletor rápido
(scripts/coletores/rapido.py — INMET avisos, CEMADEN e Open-Meteo, de
hora em hora no GitHub Actions). Este arquivo só delega para ele, para
não quebrar comandos antigos. Correções que o coletor carrega: campo de
fim do INMET é `fim` (23:59), não `data_fim` (meia-noite do dia final)."""
import os
import subprocess
import sys

if __name__ == '__main__':
    sys.exit(subprocess.run(
        [sys.executable,
         os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      'coletores', 'rapido.py')]).returncode)
