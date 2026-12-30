#!/usr/bin/env python3
"""Conferência pré-publicação: recusa deleção de data/ e lista o zip.

Por que existe: na publicação da v1.5 (28/12/2026) o commit apagou 25
arquivos de data/ (snapshots voláteis + históricos) e 14 das 21
páginas quebraram por ~4 min; a restauração ainda reverteu
indicadores/fontes/índice da v1.5. A trava de monotonicidade dos
coletores não protege contra deleção manual no Git — este script é a
trava do lado humano, para rodar ANTES do commit/push e antes de
montar o zip.

Uso:
  python3 scripts/conferir_publicacao.py
      Confere o working tree contra HEAD (staged + não staged) e
      arquivos novos não rastreados. Exit 2 se houver deleção em
      data/ (ou renomeação que apaga data/), 0 se estiver limpo
      nesse quesito. Imprime o checklist de conferência.
  python3 scripts/conferir_publicacao.py --staged
      Só o que está staged (git diff --cached).
  python3 scripts/conferir_publicacao.py --diff <ref>
      Diff contra uma ref (ex.: origin/main) — confere o que o push
      levaria.
  python3 scripts/conferir_publicacao.py --zip
      Só imprime a lista exata incluir/excluir do zip de publicação.

Regra do zip (nunca apaga data/ no destino): o zip leva código,
páginas e os dados estáticos/anuais; os voláteis gerados pelos
coletores NÃO vão no zip e, na descompactação, a pasta data/ do
destino não é substituída — extrair por cima sem apagar, ou excluir
data/ volátil da extração. Se o git status mostrar deleção em data/
depois de descompactar, parar: restaurar com
`git checkout HEAD -- data/` antes de qualquer `git add`.

Somente biblioteca padrão + git no PATH.
"""
import argparse
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Voláteis: gerados/atualizados pelos coletores no GitHub Actions.
# Nunca vão no zip e nunca podem ser apagados numa publicação —
# a versão boa é a que está no repositório, não a da pasta local.
VOLATEIS = [
    'data/status.json',
    # frescor é derivado do status pelos coletores a cada rodada
    # (scripts/gerar_frescor.py, v1.21.1): nunca vai no zip. Na v1.21
    # ele foi gerado localmente, de um status congelado em 23/12, e a
    # publicação o regrediu no site por cima do estado real do repo.
    'data/frescor.json',
    'data/chuva.json', 'data/rios.json', 'data/alertas.json',
    'data/cemaden.json', 'data/clima.json', 'data/reservatorios.json',
    'data/historico/chuva-ana.json', 'data/historico/rios-ana.json',
    'data/historico/sibh.json', 'data/historico/reservatorios-ons.json',
    'data/historico/cemaden.json', 'data/historico/inmet-avisos.json',
    'data/historico/previsoes.json', 'data/historico/era5.json',
    'data/historico/oni.json', 'data/historico/cetesb-ar.json',
    'data/historico/inpe-focos.json',
    'data/historico/saeg-qualidade.json',
    'data/meteorologia/avisos-inmet.json',
    'data/meteorologia/guaratingueta-hoje.json',
    'data/meteorologia/historico-recente.json',
    'data/meteorologia/status-atualizacao.json',
]

# Lista exata do zip de publicação (v1.6). Incluir: código/páginas +
# dados estáticos, anuais ou gerados localmente que a versão atualiza.
# bcb/siconfi/referencias entram SÓ quando a publicação mexe neles de
# propósito (ex.: enxugamento do Siconfi na v1.6) — nas seguintes, se
# o coletor já avançou no repositório, tirar do zip para não regredir.
ZIP_INCLUIR = [
    '*.html', 'assets/**', 'scripts/**', 'worker/**', 'docs/**',
    '.github/**', '.gitignore', 'README.md', 'LICENSE',
    'llms.txt', 'manual-ia.md',
    'data/indicadores.json', 'data/fontes.json',
    'data/fontes-registro.json', 'data/indice-dados.json',
    'data/financas.json', 'data/mottas.json', 'data/planos.json',
    'data/territorio.json', 'data/catalogo.json',
    'data/piagui.json', 'data/jardim-rony.json', 'data/barragens.json',
    'data/saneamento.json', 'data/plano-diretor.json',
    'data/mobilidade.json', 'data/internet.json', 'data/inpe.json',
    'data/geografia/**',
    'data/historico/README.md', 'data/historico/referencias.json',
    'data/historico/bcb.json', 'data/historico/siconfi.json',
]
ZIP_EXCLUIR = VOLATEIS + [
    '*.zip', '__pycache__/**', '*.pyc', '.env*', 'credentials*',
    'secrets*', '*.tmp',
]

CHECKLIST = [
    'git status sem deleção (D) em data/ — este script recusa se houver',
    'indicadores.json/fontes.json são os da versão nova (não regredir '
    'para a base pré-versão, como na restauração da v1.5)',
    'indice-dados.json regenerado listando financas/mottas/bcb/'
    'siconfi/manual-ia/llms (conferir total de arquivos)',
    'financas.json com meta.versao/gerado_em da versão e números '
    'conferidos (receita, pessoal %RCL, IPCA, Selic, população)',
    'zip sem data/ volátil (lista --zip) e descompactação sem apagar '
    'a pasta data/ do destino',
    'depois de descompactar: rodar este script de novo antes do '
    'git add; deleção em data/ = restaurar `git checkout HEAD -- data/`',
    'versão do rodapé (gerar_paginas.py) = versão dos scripts '
    '(coletores/comum.py VERSAO)',
    'frescor.json fora do zip: ele é dos coletores (gerado do status '
    'do repo a cada rodada, v1.21.1); incluí-lo regrediu o site na v1.21',
]


def _git(*args):
    resultado = subprocess.run(['git', '-C', RAIZ, *args],
                               capture_output=True, text=True)
    if resultado.returncode != 0:
        print(f'[erro] git {" ".join(args)}: {resultado.stderr.strip()}')
        return None
    return resultado.stdout


def _mudancas(args):
    """[(status, caminho)] de um git diff --name-status."""
    saida = _git('diff', '--name-status', *args)
    if saida is None:
        return None
    mudancas = []
    for linha in saida.splitlines():
        partes = linha.split('\t')
        if len(partes) >= 2:
            mudancas.append((partes[0], partes[-1]))
    return mudancas


def conferir(mudancas, rotulo):
    delecoes_data = [c for s, c in mudancas
                     if s.startswith('D') and c.startswith('data/')]
    delecoes_volateis = [c for c in delecoes_data if c in VOLATEIS]
    outras = [(s, c) for s, c in mudancas if c not in delecoes_data]
    print(f'== {rotulo}: {len(mudancas)} mudança(s) ==')
    for status, caminho in mudancas:
        marca = '  <-- DELEÇÃO EM data/ RECUSADA' \
            if caminho in delecoes_data else ''
        print(f'  {status}\t{caminho}{marca}')
    if delecoes_data:
        print(f'\nRECUSADO: {len(delecoes_data)} deleção(ões) em data/ '
              f'({len(delecoes_volateis)} volátil(is)). Publicação não '
              f'pode apagar dado que o coletor mantém no repositório.')
        print('Restaurar antes de commitar:  git checkout HEAD -- data/')
        print('Se a deleção for intencional e aprovada, fazer em commit '
              'separado e nomeado, nunca junto da publicação.')
        return 2
    print('OK: nenhuma deleção em data/.')
    if outras:
        print(f'({len(outras)} outra(s) mudança(s) para conferir no '
              f'checklist abaixo.)')
    return 0


def imprimir_zip():
    print('ZIP DE PUBLICAÇÃO — INCLUIR:')
    for item in ZIP_INCLUIR:
        print(f'  {item}')
    print('ZIP DE PUBLICAÇÃO — EXCLUIR (nunca apagar data/ volátil '
          'no destino):')
    for item in ZIP_EXCLUIR:
        print(f'  {item}')
    print('Nota: historico/bcb.json, siconfi.json e referencias.json '
          'só entram quando a publicação mexe neles de propósito; '
          'se o coletor já avançou no repositório, tirar do zip.')


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--staged', action='store_true',
                    help='só o que está staged')
    ap.add_argument('--diff', metavar='REF',
                    help='diff contra uma ref (ex.: origin/main)')
    ap.add_argument('--zip', action='store_true',
                    help='só a lista incluir/excluir do zip')
    a = ap.parse_args()
    if a.zip:
        imprimir_zip()
        return 0
    if a.diff:
        mudancas = _mudancas([a.diff])
        rotulo = f'diff contra {a.diff}'
    elif a.staged:
        mudancas = _mudancas(['--cached'])
        rotulo = 'staged'
    else:
        mudancas = _mudancas(['HEAD'])
        rotulo = 'working tree contra HEAD'
        novos = _git('ls-files', '--others', '--exclude-standard')
        if novos:
            print('Arquivos novos não rastreados (conferir se entram):')
            for caminho in novos.splitlines():
                print(f'  ?\t{caminho}')
    if mudancas is None:
        print('Rodar dentro do repositório git do Observatório '
              '(a pasta local de trabalho pode não ser o repo).')
        return 1
    codigo = conferir(mudancas, rotulo)
    print('\nCHECKLIST DE PUBLICAÇÃO:')
    for item in CHECKLIST:
        print(f'  [ ] {item}')
    print()
    imprimir_zip()
    return codigo


if __name__ == '__main__':
    sys.exit(main())
