#!/usr/bin/env python3
"""Infraestrutura comum dos coletores autônomos do Observatório.

Finalidade: baixar, validar e gravar dados das fontes públicas sem
duplicar nem inventar, e registrar o que aconteceu em cada rodada.
Entradas: URLs das fontes (fontes.py, bcb.py, siconfi.py) e o histórico
em data/historico/.
Saídas: histórico atualizado, data/status.json (estado por fonte +
log das últimas rodadas) e datas em data/fontes-registro.json.
Quem chama: rapido.py (cron horário; execução real a cada 4–7 h pelo
atraso do schedule do GitHub), diario.py (cron 05h40 BRT; execução real
~12h40 BRT) e mensal.py (Siconfi), via executar_fontes.

Somente biblioteca padrão. Regras inegociáveis:
- vazio/sem leitura é None (null), nunca zero;
- validação de esquema e faixa antes de gravar; fora da faixa, o registro
  é descartado e contado, nunca "corrigido" por chute;
- merge idempotente por chave: rodar de novo com a mesma fonte não duplica
  nem altera o histórico;
- isolamento por fonte: quem chama captura a exceção, registra no
  status.json e segue para a próxima fonte;
- monotonicidade: gravar_json recusa (RegressaoError, arquivo mantido)
  qualquer objeto cuja última data ou cujo ultima_coleta_ok por fonte
  tenha regredido em relação ao arquivo já gravado — rede de segurança
  contra rollback por zip manual com data/ volátil (28/12/2026).
"""
import json
import os
import re
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(RAIZ, 'data')
HISTORICO = os.path.join(DATA, 'historico')
METEOROLOGIA = os.path.join(DATA, 'meteorologia')
BRT = timezone(timedelta(hours=-3))
# Carimbo único da ferramenta: scripts que geram arquivo usam esta
# constante, para o carimbo interno nunca divergir da versão do site.
VERSAO = 'v1.5 Beta'
UA = ('observatorio-guaratingueta/1.4 '
      '(+https://tittao.github.io/observatorio-guaratingueta/)')


def agora_brt():
    return datetime.now(BRT)


def agora_iso():
    return agora_brt().isoformat(timespec='seconds')


def parse_dt_brt(valor):
    """Instante de qualquer formato das fontes, convertido para BRT (aware).

    Aceita ISO com Z ou offset (UTC de verdade: converte, não só remove
    o Z — esse era o deslocamento de 3 h da auditoria de 28/12/2026),
    'AAAA-MM-DD HH:MM' e 'AAAA-MM-DD' sem fuso (horário local BRT, como
    o INMET publica inicio/fim) e o sufixo ' UTC' do CEMADEN.
    Devolve None se não reconhecer."""
    if valor is None:
        return None
    texto = str(valor).strip()
    if not texto:
        return None
    fuso = None
    if texto.endswith(' UTC'):
        texto, fuso = texto[:-4].strip(), timezone.utc
    elif texto.endswith(('Z', 'z')):
        texto, fuso = texto[:-1] + '+00:00', 'iso'
    try:
        dt = datetime.fromisoformat(texto)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=fuso or BRT)
    return dt.astimezone(BRT)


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


class RegressaoError(RuntimeError):
    """Gravação recusada pela trava de monotonicidade (arquivo mantido)."""


# Chaves cuja data NÃO entra na trava: carimbo de geração (sempre agora),
# janela de vigência/previsão (futuro legítimo que encolhe quando o aviso
# vence ou a previsão encurta) — o que a trava protege é a última data
# DE DADO e o ultima_coleta_ok de cada fonte.
_CHAVES_FORA_DA_TRAVA = {'gerado_em', 'atualizado_em', 'inicio', 'fim',
                         'data_prevista', 'data_previsao'}
_RE_DATA = re.compile(r'^\d{4}-\d{2}-\d{2}([T ].*)?$')


def _ultima_data_dado(objeto, chave=None):
    """Maior instante-data presente no objeto (None se não houver)."""
    maior = None
    if isinstance(objeto, dict):
        for k, v in objeto.items():
            if k in _CHAVES_FORA_DA_TRAVA:
                continue
            candidato = _ultima_data_dado(v, k)
            if candidato and (maior is None or candidato > maior):
                maior = candidato
    elif isinstance(objeto, (list, tuple)):
        for v in objeto:
            candidato = _ultima_data_dado(v, chave)
            if candidato and (maior is None or candidato > maior):
                maior = candidato
    elif isinstance(objeto, str) and _RE_DATA.match(objeto.strip()):
        maior = parse_dt_brt(objeto)
    return maior


def _coletas_ok(objeto):
    """{fonte: instante} do ultima_coleta_ok de um status.json."""
    if not isinstance(objeto, dict) or not isinstance(objeto.get('fontes'), dict):
        return {}
    return {nome: parse_dt_brt(info.get('ultima_coleta_ok'))
            for nome, info in objeto['fontes'].items()
            if isinstance(info, dict) and info.get('ultima_coleta_ok')}


def verificar_monotonicidade(caminho, objeto):
    """Recusa gravar por cima de arquivo mais novo que o objeto.

    Compara com o arquivo existente: (1) ultima_coleta_ok de cada fonte
    (status.json) não pode regredir nem sumir; (2) a última data de dado
    do objeto não pode ser anterior à do arquivo. Regressão levanta
    RegressaoError com log claro e o arquivo existente fica intacto —
    é a trava contra o rollback de 28/12/2026 (zip com data/ velho).
    Arquivo novo ou ilegível não trava (ilegível é problema de quem lê)."""
    if not os.path.exists(caminho):
        return
    try:
        with open(caminho, encoding='utf-8') as f:
            existente = json.load(f)
    except Exception:
        return
    nome = os.path.relpath(caminho, RAIZ)
    ok_existente, ok_novo = _coletas_ok(existente), _coletas_ok(objeto)
    for fonte, instante in sorted(ok_existente.items()):
        novo = ok_novo.get(fonte)
        if novo is None or novo < instante:
            msg = (f'[MONOTONICIDADE] gravação recusada em {nome}: '
                   f'ultima_coleta_ok de "{fonte}" regrediria de '
                   f'{instante.isoformat(timespec="seconds")} para '
                   f'{novo.isoformat(timespec="seconds") if novo else "ausente"}. '
                   f'Arquivo existente mantido; provável base velha/rollback.')
            print(msg, flush=True)
            raise RegressaoError(msg)
    # Séries por exercício (Siconfi) não têm data ISO: o maior exercício
    # guardado também não pode regredir.
    def maior_exercicio(obj):
        if isinstance(obj, dict):
            valores = [v for k, v in obj.items()
                       if k == 'exercicio' and isinstance(v, int)]
            valores += [maior_exercicio(v) for v in obj.values()]
            valores = [v for v in valores if v is not None]
            return max(valores) if valores else None
        if isinstance(obj, (list, tuple)):
            valores = [maior_exercicio(v) for v in obj]
            valores = [v for v in valores if v is not None]
            return max(valores) if valores else None
        return None

    exercicio_existente = maior_exercicio(existente)
    exercicio_novo = maior_exercicio(objeto)
    if exercicio_existente and (exercicio_novo is None
                                or exercicio_novo < exercicio_existente):
        msg = (f'[MONOTONICIDADE] gravação recusada em {nome}: maior '
               f'exercício regrediria de {exercicio_existente} para '
               f'{exercicio_novo}. Arquivo existente mantido; provável '
               f'base velha/rollback.')
        print(msg, flush=True)
        raise RegressaoError(msg)
    ultima_existente = _ultima_data_dado(existente)
    ultima_nova = _ultima_data_dado(objeto)
    if ultima_existente and (ultima_nova is None
                             or ultima_nova < ultima_existente):
        msg = (f'[MONOTONICIDADE] gravação recusada em {nome}: última data '
               f'de dado regrediria de '
               f'{ultima_existente.isoformat(timespec="seconds")} para '
               f'{ultima_nova.isoformat(timespec="seconds") if ultima_nova else "ausente"}. '
               f'Arquivo existente mantido; provável base velha/rollback.')
        print(msg, flush=True)
        raise RegressaoError(msg)


def gravar_json(caminho, objeto):
    """Gravação atômica compacta, com trava de monotonicidade.

    Só grava se o conteúdo mudou. Devolve True se gravou (mudou), False
    se já era idêntico — é isso que permite ao workflow commitar só
    quando muda. Regressão de data levanta RegressaoError sem tocar
    no arquivo (ver verificar_monotonicidade)."""
    verificar_monotonicidade(caminho, objeto)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    texto = json.dumps(objeto, ensure_ascii=False, separators=(',', ':'))
    if os.path.exists(caminho):
        with open(caminho, encoding='utf-8') as f:
            anterior = f.read()
        # gerado_em/ultima_atualizacao sozinhos não são mudança de dado
        import re
        normalizar = lambda t: re.sub(  # noqa: E731
            r'"(gerado_em|ultima_atualizacao|atualizado_em)":"[^"]+"',
            r'"\1":""', t)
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


# Salto de datum: mudança de patamar do nível que a vazão não acompanha
# (troca de régua/sensor), como o Piagui em dez/2026 (325,9 cm em 21/12 →
# 138,8 em 23/12, vazão null). Limiar: >= 100 cm entre registros a no
# máximo 3 dias, com vazão ausente num dos lados, variação de vazão
# < 20% ou em sentido contrário ao do nível. Cheia de verdade sobe nível
# E vazão juntos e não dispara.
SALTO_DATUM_CM = 100
SALTO_DATUM_DIAS = 3


def detectar_saltos_datum(registros):
    """registros: [(data_iso, nivel_cm, vazao_m3s)] ordenados por data.

    Devolve [{'de_data','para_data','de_cm','para_cm','delta_cm',
    'vazao_de','vazao_para'}] dos saltos suspeitos de troca de datum."""
    saltos = []
    validos = [(d, n, v) for d, n, v in registros if n is not None]
    for (d1, n1, v1), (d2, n2, v2) in zip(validos, validos[1:]):
        try:
            dias = (date.fromisoformat(str(d2)[:10])
                    - date.fromisoformat(str(d1)[:10])).days
        except ValueError:
            continue
        delta = n2 - n1
        if dias < 1 or dias > SALTO_DATUM_DIAS or abs(delta) < SALTO_DATUM_CM:
            continue
        if v1 is not None and v2 is not None:
            maior = max(abs(v1), abs(v2))
            acompanha = (maior > 0 and abs(v2 - v1) / maior >= 0.2
                         and (v2 - v1) * delta > 0)
            if acompanha:
                continue
        saltos.append({'de_data': str(d1)[:10], 'para_data': str(d2)[:10],
                       'de_cm': round(n1, 1), 'para_cm': round(n2, 1),
                       'delta_cm': round(delta, 1),
                       'vazao_de': v1, 'vazao_para': v2})
    return saltos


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
        self.dados['versao_ferramenta'] = VERSAO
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
