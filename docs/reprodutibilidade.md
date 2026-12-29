# Reprodutibilidade — pacote congelado, hashes e DOI

Versão documentada: **v1.15.1 Beta, 29/12/2026**. Autor: Cristoferson Vila Nova
Fontes. Este documento diz como congelar uma versão do Observatório para
citação acadêmica, gerar e conferir os hashes do pacote, rerodar a validação
e — quando o autor decidir — registrar um DOI no Zenodo. **Nenhuma conta é
criada por este documento**; os passos do Zenodo são para o autor executar
depois, com a própria conta.

## O que é o pacote congelado

O site publicado muda todo dia (coletores horários/diários/mensais). Para
citar, auditar ou submeter artigo, congela-se uma **versão**: um zip imutável
com código, documentação e os dados exatamente como estavam na data da
versão, acompanhado de um manifesto de hashes. Quem baixar o pacote deve
conseguir (a) conferir que os arquivos são os mesmos (hash), (b) abrir o site
localmente e (c) rerodar a validação e obter os mesmos números publicados.

Entra no pacote:

- Código e páginas: `*.html`, `assets/`, `scripts/` (inclusive
  `scripts/coletores/`), `worker/worker.js` (sem segredos — ver abaixo).
- Documentação: `README.md`, `LICENSE`, `CITATION.cff`, `DATA_LICENSE.md`,
  `docs/`, `manual-ia.md`, `llms.txt`.
- Dados da versão: `data/*.json` e `data/historico/` **como publicados na
  data do congelamento**, incluindo `data/validacao.json` — é esse retrato
  que sustenta os números citados, mesmo que os coletores sigam atualizando o
  site depois.

Não entra no pacote:

- **Segredos**: chaves de API, tokens, senhas, variáveis de ambiente do Worker
  e qualquer credencial. O código do Worker entra; os segredos configurados
  na Cloudflare, não. Antes de zipar, procurar por `key`, `token`, `secret` e
  `password` nos arquivos incluídos.
- Caches e artefatos locais: `__pycache__/`, `.git/`, arquivos temporários,
  bancos locais de trabalho fora do repositório.
- Documentos oficiais de uso restrito (ex.: PSB/PAE dos Mottas) — ver
  [`DATA_LICENSE.md`](../DATA_LICENSE.md): o pacote leva só os indicadores
  derivados já publicados.

Nome sugerido do arquivo: `observatorio-guaratingueta-v1.10-beta.zip`
(trocar a versão a cada congelamento). Registrar junto: data do
congelamento, versão, quem gerou e o hash do próprio zip.

## Gerar o manifesto de hashes (SHA-256)

O manifesto lista cada arquivo do pacote com seu SHA-256, em ordem
alfabética de caminho, para conferência arquivo a arquivo. Gerar **antes** de
zipar, sobre a pasta do pacote, e incluir o manifesto dentro do zip como
`MANIFEST.sha256` (o manifesto não lista a si mesmo; o hash do zip é
registrado fora dele).

Linux/macOS, na pasta do pacote:

```bash
find . -type f ! -name 'MANIFEST.sha256' -print0 \
  | sort -z \
  | xargs -0 sha256sum > MANIFEST.sha256
sha256sum observatorio-guaratingueta-v1.10-beta.zip
```

Windows (PowerShell), na pasta do pacote:

```powershell
Get-ChildItem -Recurse -File |
  Where-Object { $_.Name -ne 'MANIFEST.sha256' } |
  Sort-Object FullName |
  ForEach-Object {
    $h = (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower()
    $rel = $_.FullName.Substring((Get-Location).Path.Length + 1) -replace '\\','/'
    "$h  $rel"
  } | Set-Content -Encoding utf8 MANIFEST.sha256
(Get-FileHash ..\observatorio-guaratingueta-v1.10-beta.zip -Algorithm SHA256).Hash
```

Alternativa multiplataforma (Python 3, sem dependências), útil para gerar e
conferir com o mesmo script:

```python
#!/usr/bin/env python3
"""Gera ou confere MANIFEST.sha256 da pasta atual."""
import hashlib, pathlib, sys

raiz = pathlib.Path(".")
arquivos = sorted(
    p for p in raiz.rglob("*")
    if p.is_file() and p.name != "MANIFEST.sha256"
)

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()

if "--conferir" in sys.argv:
    esperado = {}
    for linha in pathlib.Path("MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        if linha.strip():
            digest, caminho = linha.split(None, 1)
            esperado[caminho.strip().lstrip("*")] = digest
    problemas = []
    for caminho, digest in esperado.items():
        p = raiz / caminho
        if not p.is_file():
            problemas.append(f"AUSENTE  {caminho}")
        elif sha256(p) != digest:
            problemas.append(f"DIVERGE  {caminho}")
    extras = [str(p) for p in arquivos if str(p) not in esperado]
    problemas += [f"EXTRA    {c}" for c in extras]
    print("\n".join(problemas) if problemas else "OK: manifesto confere.")
    sys.exit(1 if problemas else 0)
else:
    linhas = [f"{sha256(p)}  {p.as_posix()}" for p in arquivos]
    pathlib.Path("MANIFEST.sha256").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"{len(linhas)} arquivos no manifesto.")
```

Conferir um pacote recebido: descompactar, rodar o script com `--conferir`
(ou `sha256sum -c MANIFEST.sha256` no Linux) e comparar o hash do zip com o
publicado. Qualquer divergência invalida a citação daquela cópia — baixar de
novo da fonte oficial.

## Rerodar e conferir os números

Na pasta descompactada (Python 3; abrir o HTML direto do disco não funciona,
o navegador bloqueia a leitura dos JSON locais):

```bash
python3 -m http.server 8000        # site em http://localhost:8000
python3 scripts/validacao.py       # regenera data/validacao.json
```

A validação lê o histórico canônico versionado (`data/historico/`) e os
snapshots do pacote; rerodada sobre o mesmo pacote, deve reproduzir os
números da versão. Para a v1.9 Beta (base dos números do
[`artigo-roteiro.md`](artigo-roteiro.md)), os valores de conferência são:
2.653 dias avaliáveis no hindcast 2019–2026; laranja ou mais em 12,29%
(326 dias); matriz TP 8 / FP 318 / FN 0 / TN 2.327, POD 1,00 (IC95
0,676–1,00), FAR 0,975, CSI 0,025; ERA5 × ANA diário com n = 2.785, viés
−0,839 mm/dia, MAE 3,17 mm, r = 0,509; Open-Meteo com 0 pares válidos;
correlação defluência × vazão pré-branqueada máxima de 0,155 (3 dias). Se um
número mudar, ou o pacote não é o da versão, ou a validação foi alterada —
registrar a divergência em vez de citar o número novo como se fosse o antigo.

Regenerar páginas e snapshots (só faz sentido com os dados da época; coletor
ao vivo traz dado novo e muda o retrato):

```bash
python3 scripts/gerar_snapshots.py    # data/*.json a partir do histórico
python3 scripts/gerar_fontes.py       # fontes, catálogo e camadas capturadas
python3 scripts/gerar_paginas.py      # cascas .html (não editar HTML à mão)
python3 scripts/gerar_indice_dados.py # índice da página Baixar dados brutos
python3 scripts/conferir_publicacao.py
```

## DOI no Zenodo — passo a passo para o autor executar depois

Objetivo: cada versão congelada ganha um DOI citável, e o conjunto ganha um
DOI de conceito que sempre aponta para a versão mais recente. O Zenodo lê os
metadados do `CITATION.cff` da raiz do repositório. **Estes passos criam conta
e publicam registro público — só o autor executa, quando decidir.** Nada aqui
foi feito ainda.

1. **Conta**: criar conta no Zenodo (zenodo.org) com o e-mail que o autor
   quer associado às publicações, ou entrar com a conta do GitHub. Se o autor
   tiver ou criar ORCID, vincular ao perfil do Zenodo — o ORCID é dele, nunca
   inventado nem preenchido por terceiros.
2. **Conectar o GitHub**: no Zenodo, em *Settings → GitHub* (ou *GitHub*
   no menu do perfil), autorizar o acesso e ativar o interruptor do
   repositório `tittao/observatorio-guaratingueta`. A partir daí, cada
   *release* nova no GitHub é arquivada automaticamente no Zenodo.
3. **Conferir os metadados antes da primeira release**: `CITATION.cff` na
   raiz com autor, título, versão e data corretos (o Zenodo importa daí);
   `LICENSE` MIT presente; `DATA_LICENSE.md` explicando que os dados de
   terceiros não são relicenciados. Se quiser metadados mais ricos no Zenodo
   (palavras-chave, comunidades, licença dos dados), avaliar um
   `.zenodo.json` na raiz — arquivo opcional, ainda **não** criado neste
   repositório; se criado, ele passa a prevalecer sobre o `CITATION.cff` na
   importação, então os dois precisam ficar consistentes.
4. **Publicar a release da versão**: no GitHub, criar a tag da versão (ex.:
   `v1.10-beta`) e a release correspondente, anexando o zip do pacote
   congelado e o `MANIFEST.sha256`. É a release — não um commit comum — que
   dispara o arquivamento.
5. **Conferir o registro no Zenodo**: abrir o depósito gerado, revisar título,
   autor, versão, data, licença (MIT para o código) e descrição; corrigir o
   que a importação tiver trazido errado. Anotar os dois DOIs: o **da versão**
   (para citar exatamente o pacote usado num artigo) e o **de conceito**
   (para citar o Observatório em geral).
6. **Atualizar a citação**: depois que o DOI existir, acrescentar o DOI da
   versão ao `CITATION.cff` (campo `doi:`) e à página Metodologia e Fontes
   na versão seguinte — nunca antes, para não publicar identificador que
   ainda não resolve.
7. **Versões seguintes**: repetir os passos 4–6 a cada congelamento. Não
   editar nem apagar depósito já publicado para "corrigir" uma versão:
   publica-se uma versão nova, e o DOI de conceito passa a apontar para ela.

Alternativa sem GitHub: upload manual do zip direto no Zenodo (*New upload*),
preenchendo os metadados à mão. Funciona, mas perde o vínculo automático
release → depósito; a integração com o GitHub é o caminho recomendado para
este repositório.

## Checklist do congelamento

- [ ] Versão e data fechadas; `CITATION.cff` atualizado (versão/data).
- [ ] Sem segredos no pacote (busca por `key`/`token`/`secret`/`password`).
- [ ] `data/` é o retrato da data da versão, com `data/validacao.json`.
- [ ] `MANIFEST.sha256` gerado e conferido; hash do zip registrado.
- [ ] Site abre localmente e `scripts/validacao.py` reproduz os números.
- [ ] Zip guardado fora do site (release do GitHub e/ou Zenodo), com a
      versão no nome do arquivo.
