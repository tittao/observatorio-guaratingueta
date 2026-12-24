#!/usr/bin/env python3
"""Infraestrutura comum dos coletores autônomos do Observatório.

Finalidade: baixar, validar e gravar dados das fontes públicas sem
duplicar nem inventar, e registrar o que aconteceu em cada rodada.
Entradas: URLs das fontes (fontes.py) e o histórico em data/historico/.
Saídas: histórico atualizado, data/status.json (estado por fonte +
log das últimas rodadas) e datas em data/fontes-registro.json.
Quem chama: rapido.py (horário) e diario.py (05h40), via executar_fontes.

Somente biblioteca padrão. Regras inegociáveis:
- vazio/sem leitura é None (null), nunca zero;
- validação de esquema e faixa antes de gravar; fora da faixa, o registro
  é descartado e contado, nunca "corrigido" por chute;
- merge idempotente por chave: rodar de novo com a mesma fonte não duplica
  nem altera o histórico;
- isolamento por fonte: quem chama captura a exceção, registra no
  status.json e segue para a próxima fonte.
"""
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(RAIZ, 'data')
HISTORICO = os.path.join(DATA, 'historico')
METEOROLOGIA = os.path.join(DATA, 'meteorologia')
BRT = timezone(timedelta(hours=-3))
UA = 'observatorio-guaratingueta/1.1 (+https://tittao.github.io/observatorio-guaratingueta/)'


def agora_brt():
    return datetime.now(BRT)


def agora_iso():
    return agora_brt().isoformat(timespec='seconds')


def baixar(url, timeout=60, tentativas=3, cabecalhos=None):
    """GET com retentativas e backoff. Devolve bytes."""
    ultimo = None
    for i in range(tentativas):
        try:
            req = urllib.request.Request(
                url, headers={'User-Agent': UA, **(cabecalhos or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # rede/HTTP: tenta de novo, depois propaga
            ultimo = e
            if i < tentativas - 1:
                time.sleep(2 ** i * 2)
    raise RuntimeError(f'falha ao baixar {url}: {ultimo}')


def baixar_json(url, **kw):
    return json.loads(baixar(url, **kw).decode('utf-8'))


def caminho_historico(nome):
    return os.path.join(HISTORICO, nome)


def carregar_historico(nome):
    with open(caminho_historico(nome), encoding='utf-8') as f:
        return json.load(f)


def gravar_json(caminho, objeto):
    """Gravação atômica compacta. Só grava se o conteúdo mudou.

    Devolve True se gravou (mudou), False se já era idêntico — é isso que
    permite ao workflow commitar só quando muda."""
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    texto = json.dumps(objeto, ensure_ascii=False, separators=(',', ':'))
    if os.path.exists(caminho):
        with open(caminho, encoding='utf-8') as f:
            anterior = f.read()
        # gerado_em/ultima_atualizacao sozinhos não são mudança de dado
        import re
        normalizar = lambda t: re.sub(  # noqa: E731
            r'"(gerado_em|ultima_atualizacao)":"[^"]+"', r'"\1":""', t)
        if normalizar(anterior) == normalizar(texto):
            return False
    temporario = caminho + '.tmp'
    with open(temporario, 'w', encoding='utf-8') as f:
        f.write(texto)
    os.replace(temporario, caminho)
    return True


def gravar_historico(nome, objeto):
    return gravar_json(caminho_historico(nome), objeto)


def arredondar(valor, casas=2):
    return None if valor is None else round(float(valor), casas)


def numero(valor):
    """Converte para float; vazio/'-'/'--'/None viram None, nunca zero."""
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip().replace(',', '.')
    if texto in ('', '-', '--', 'null', 'None'):
        return None
    try:
        return float(texto)
    except ValueError:
        return None


def dentro(valor, minimo, maximo):
    """None passa (sem leitura); número fora da faixa reprova o registro."""
    return valor is None or minimo <= valor <= maximo


def merge_linhas(existentes, novas, chave, qualidade=None):
    """Merge idempotente de linhas (listas) por chave.

    chave(linha) -> tupla. qualidade(linha) -> número comparável: a linha
    nova só substitui a existente se a qualidade for >= (ex.: nº de
    leituras do dia — janela sobreposta nunca piora um dia já fechado).
    Sem qualidade, substitui se diferente (fonte revisou o valor).
    Devolve (linhas_ordenadas, n_novas, n_atualizadas)."""
    mapa = {chave(l): l for l in existentes}
    n_novas = n_atualizadas = 0
    for linha in novas:
        k = chave(linha)
        if k not in mapa:
            mapa[k] = linha
            n_novas += 1
        elif mapa[k] != linha:
            if qualidade is None or qualidade(linha) >= qualidade(mapa[k]):
                mapa[k] = linha
                n_atualizadas += 1
    return [mapa[k] for k in sorted(mapa)], n_novas, n_atualizadas


def merge_dicts(existentes, novos, chave):
    """Idem para registros dict (avisos INMET, focos INPE...)."""
    mapa = {chave(r): r for r in existentes}
    n_novas = n_atualizadas = 0
    for registro in novos:
        k = chave(registro)
        if k not in mapa:
            mapa[k] = registro
            n_novas += 1
        elif mapa[k] != registro:
            mapa[k] = registro
            n_atualizadas += 1
    return [mapa[k] for k in sorted(mapa, key=lambda k: str(k))], n_novas, n_atualizadas


class Status:
    """data/status.json: última coleta OK/erro por fonte, falhas seguidas."""

    def __init__(self):
        self.caminho = os.path.join(DATA, 'status.json')
        if os.path.exists(self.caminho):
            with open(self.caminho, encoding='utf-8') as f:
                self.dados = json.load(f)
        else:
            self.dados = {'fontes': {}}
        self.dados.setdefault('fontes', {})
        # Log de rodadas (item 1 da v1.1): semeado uma única vez a partir
        # do estado já registrado — nenhuma rodada passada é inventada.
        if 'rodadas' not in self.dados and self.dados['fontes']:
            resultados = {}
            for nome, f in sorted(self.dados['fontes'].items()):
                resultados[nome] = {
                    'status': f.get('status'),
                    'detalhe': f.get('detalhe', ''),
                    'erro': f.get('erro'),
                    'registros_novos': f.get('registros_novos', 0),
                    'registros_atualizados': f.get('registros_atualizados', 0),
                    'registros_descartados_validacao':
                        f.get('registros_descartados_validacao', 0),
                }
            ultima = max((f.get('ultima_tentativa') or ''
                          for f in self.dados['fontes'].values()), default='')
            self.dados['rodadas'] = [{
                'coletor': 'registro inicial (teste dos coletores)',
                'inicio': ultima, 'fim': ultima, 'resultados': resultados,
            }]
        self.dados.setdefault('rodadas', [])

    def ok(self, fonte, detalhe='', novos=0, atualizados=0, descartados=0):
        anterior = self.dados['fontes'].get(fonte, {})
        self.dados['fontes'][fonte] = {
            'status': 'ok',
            'ultima_tentativa': agora_iso(),
            'ultima_coleta_ok': agora_iso(),
            'falhas_seguidas': 0,
            'erro': None,
            'detalhe': detalhe,
            'registros_novos': novos,
            'registros_atualizados': atualizados,
            'registros_descartados_validacao': descartados,
        }
        if anterior.get('ultima_coleta_ok') and novos == 0 and atualizados == 0:
            # mantém o carimbo da última coleta que trouxe dado? Não: coleta
            # OK sem novidade também é coleta OK (fonte viva, sem dado novo).
            pass

    def erro(self, fonte, excecao):
        anterior = self.dados['fontes'].get(fonte, {})
        self.dados['fontes'][fonte] = {
            'status': 'erro',
            'ultima_tentativa': agora_iso(),
            'ultima_coleta_ok': anterior.get('ultima_coleta_ok'),
            'falhas_seguidas': anterior.get('falhas_seguidas', 0) + 1,
            'erro': f'{type(excecao).__name__}: {excecao}'[:500],
            'detalhe': anterior.get('detalhe', ''),
            'registros_novos': 0,
            'registros_atualizados': 0,
            'registros_descartados_validacao': 0,
        }

    def gravar(self):
        self.dados['gerado_em'] = agora_iso()
        self.dados['fontes'] = dict(sorted(self.dados['fontes'].items()))
        # Mantém as últimas 20 rodadas; o site exibe as 5 mais recentes.
        self.dados['rodadas'] = self.dados.get('rodadas', [])[-20:]
        gravou = gravar_json(self.caminho, self.dados)
        self._atualizar_registro_fontes()
        return gravou

    def _atualizar_registro_fontes(self):
        """Carimba data/fontes-registro.json com a última coleta OK de
        cada fonte dinâmica. Fonte estática não é tocada (data de captura).
        Falha aqui nunca derruba a coleta: o registro é exibição, não dado."""
        caminho = os.path.join(DATA, 'fontes-registro.json')
        try:
            with open(caminho, encoding='utf-8') as f:
                registro = json.load(f)
            for fonte in registro.get('fontes', []):
                chave = fonte.get('chave_status')
                estado = self.dados['fontes'].get(chave or '', {})
                if estado.get('ultima_coleta_ok'):
                    fonte['ultima_atualizacao'] = estado['ultima_coleta_ok']
            registro['atualizado_em'] = agora_iso()
            gravar_json(caminho, registro)
        except Exception as e:
            print(f'[aviso] fontes-registro.json não atualizado: {e}',
                  flush=True)


def executar_fontes(fontes, status, coletor='coletor'):
    """Roda cada fonte isolada e registra a rodada no log do status.json.

    fontes: [(nome, função)]; a função devolve dict com
    detalhe/novos/atualizados/descartados. Uma falha não derruba as
    outras; o resumo impresso é o log do workflow e a rodada gravada é
    o que a página Metodologia e Fontes exibe (certo × errado por fonte).
    """
    inicio = agora_iso()
    resumo = {}
    for nome, funcao in fontes:
        try:
            resultado = funcao() or {}
            status.ok(nome, resultado.get('detalhe', ''),
                      resultado.get('novos', 0), resultado.get('atualizados', 0),
                      resultado.get('descartados', 0))
            resumo[nome] = {'status': 'ok', **resultado}
            print(f'[ok] {nome}: {resultado.get("detalhe", "")} '
                  f'(novos={resultado.get("novos", 0)} '
                  f'atualizados={resultado.get("atualizados", 0)} '
                  f'descartados={resultado.get("descartados", 0)})', flush=True)
        except Exception as e:
            status.erro(nome, e)
            resumo[nome] = {'status': 'erro', 'erro': str(e)}
            print(f'[ERRO] {nome}: {type(e).__name__}: {e}', flush=True)
    status.dados.setdefault('rodadas', []).append({
        'coletor': coletor, 'inicio': inicio, 'fim': agora_iso(),
        'resultados': {
            nome: {
                'status': r.get('status'),
                'detalhe': r.get('detalhe', ''),
                'erro': r.get('erro'),
                'registros_novos': r.get('novos', 0),
                'registros_atualizados': r.get('atualizados', 0),
                'registros_descartados_validacao': r.get('descartados', 0),
            } for nome, r in resumo.items()
        },
    })
    return resumo
