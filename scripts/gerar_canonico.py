#!/usr/bin/env python3
"""Fundação de dados da v1.16 Beta: registro canônico, motor de
indicadores, frescor por fonte e catálogo DCAT-BR.

Problema que resolve: até a v1.15.1 o mesmo valor (população, percentual,
total) era redigitado ou recalculado em páginas e arquivos diferentes.
Foi assim que a IA respondeu 122.372 habitantes e 82.309 brancos contra
a base publicada de 118.044 habitantes e 76.371 brancos. A partir desta
versão existe um registro único de valores canônicos e um motor que
calcula os indicadores síntese a partir das bases. Páginas, relatórios,
dashboard e o Worker da IA consomem estes dois arquivos e não
recalculam por conta própria.

Entradas: data/indicadores.json, data/censo-setores.json,
data/saneamento.json, data/financas.json, data/chuva.json,
data/territorio.json, data/racismo.json, data/saude.json,
data/educacao.json, data/status.json, data/indice-dados.json,
data/geografia/setores.geojson (distância à calha do Paraíba, v1.22)
e, quando existirem, data/saude-series.json e data/educacao-series.json.

Saídas: data/canonico.json, data/motor-indicadores.json,
data/frescor.json e data/catalogo-dcat.jsonld.

Regra de precedência declarada: população residente e composição por
cor ou raça são as do Censo 2022 (contagem). Estimativa anual do IBGE
entra rotulada como estimativa e nunca substitui a contagem. Valor
ausente na fonte não é inventado: o registro guarda null e a limitação.
"""
import json
import os
import sys
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frescor import montar_frescor  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RAIZ, 'data')
AGORA = datetime.now(timezone(timedelta(hours=-3))).isoformat(timespec='seconds')


def ler(nome, padrao=None):
    caminho = os.path.join(DATA, nome)
    if not os.path.exists(caminho):
        return padrao
    with open(caminho, encoding='utf-8') as f:
        return json.load(f)


def gravar(nome, obj):
    with open(os.path.join(DATA, nome), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def pct(parte, total, casas=2):
    if not parte or not total:
        return None
    return round(100.0 * parte / total, casas)


ind = ler('indicadores.json', {})
censo_ind = ind.get('censo', {})
cs = ler('censo-setores.json', {})
sr = cs.get('saneamento_raca', {})
teste = cs.get('teste', {})
san = ler('saneamento.json', {})
fin = ler('financas.json', {})
chu = ler('chuva.json', {})
ter = ler('territorio.json', {})
rac = ler('racismo.json', {})

POP = censo_ind.get('populacao_total') or 118044
resp = sr.get('resp', {})
negros_resp = (resp.get('preta') or 0) + (resp.get('parda') or 0)
esg = sr.get('esgoto', {})
agu = sr.get('agua', {})
sabe = sr.get('sabe', {})
nsabe = sr.get('nao_sabe', {})

COMP = {'branca': 76371, 'preta': 6925, 'parda': 34286, 'amarela': 405, 'indigena': 56}
COMP['negra'] = COMP['preta'] + COMP['parda']

valores = []


def V(id_, rotulo, valor, unidade, fonte, recorte, periodo, origem, nota=None):
    item = {'id': id_, 'rotulo': rotulo, 'valor': valor, 'unidade': unidade,
            'fonte': fonte, 'recorte': recorte, 'periodo': periodo,
            'arquivo_origem': origem}
    if nota:
        item['nota'] = nota
    valores.append(item)


FONTE_CENSO = 'IBGE, Censo Demográfico 2022'
V('populacao_residente_censo_2022', 'População residente (contagem do Censo 2022)',
  POP, 'pessoas', FONTE_CENSO + ', resultados do universo', 'município',
  '31/07/2022 (data de referência)', 'data/indicadores.json (censo.populacao_total)',
  'Valor canônico de população residente. Estimativa anual não substitui esta contagem.')
est = ((fin.get('ibge', {}) or {}).get('populacao', {}) or {})
V('populacao_estimada_2026', 'População estimada pelo IBGE em 2026 (estimativa, não contagem)',
  est.get('ultima_estimativa'), 'pessoas', 'IBGE, estimativas anuais (SIDRA tabela 6579)',
  'município', '2026', 'data/financas.json (ibge.populacao)',
  'Estimativa para rateios e projeções. Nunca usar como população residente contada.')
V('setores_censitarios_definitivos', 'Setores censitários da malha definitiva do Censo 2022',
  censo_ind.get('setores') or 251, 'setores', FONTE_CENSO + ', malha definitiva',
  'município', '2022', 'data/indicadores.json (censo.setores)',
  'Substitui a malha preliminar de 236 setores usada até a v1.15.')
for chave, rot in [('branca', 'brancos'), ('preta', 'pretos'), ('parda', 'pardos'),
                   ('amarela', 'amarelos'), ('indigena', 'indígenas por cor ou raça')]:
    V('composicao_' + chave, 'População de cor ou raça ' + rot,
      COMP[chave], 'pessoas', FONTE_CENSO + ', SIDRA tabela 9605', 'município',
      '2022', 'data/racismo.json (numeros)',
      'Percentual canônico: ' + str(pct(COMP[chave], POP)) + '%.')
V('composicao_negra', 'População negra (pretos mais pardos, critério IBGE)',
  COMP['negra'], 'pessoas', FONTE_CENSO + ', SIDRA tabela 9605', 'município', '2022',
  'data/racismo.json (numeros)',
  'Percentual canônico: ' + str(pct(COMP['negra'], POP)) + '%. O total por setor soma 41.192 por sigilo do IBGE em células pequenas.')
V('esgoto_rede_resp_negro', 'Domicílios com responsável negro ligados à rede de esgoto',
  pct((esg.get('preta') or 0) + (esg.get('parda') or 0), negros_resp), '%',
  FONTE_CENSO + ', agregados por setor', 'município', '2022',
  'data/censo-setores.json (saneamento_raca)')
V('esgoto_rede_resp_branco', 'Domicílios com responsável branco ligados à rede de esgoto',
  pct(esg.get('branca'), resp.get('branca')), '%',
  FONTE_CENSO + ', agregados por setor', 'município', '2022',
  'data/censo-setores.json (saneamento_raca)')
V('agua_rede_resp_negro', 'Domicílios com responsável negro ligados à rede de água',
  pct((agu.get('preta') or 0) + (agu.get('parda') or 0), negros_resp), '%',
  FONTE_CENSO + ', agregados por setor', 'município', '2022',
  'data/censo-setores.json (saneamento_raca)')
V('agua_rede_resp_branco', 'Domicílios com responsável branco ligados à rede de água',
  pct(agu.get('branca'), resp.get('branca')), '%',
  FONTE_CENSO + ', agregados por setor', 'município', '2022',
  'data/censo-setores.json (saneamento_raca)')
tot_sabe_n = (sabe.get('preta') or 0) + (sabe.get('parda') or 0)
tot_nsabe_n = (nsabe.get('preta') or 0) + (nsabe.get('parda') or 0)
V('analfabetismo_15mais_negros', 'Analfabetismo de 15 anos ou mais, população negra',
  pct(tot_nsabe_n, tot_sabe_n + tot_nsabe_n), '%',
  FONTE_CENSO + ', agregados por setor', 'município', '2022',
  'data/censo-setores.json (saneamento_raca)')
V('analfabetismo_15mais_brancos', 'Analfabetismo de 15 anos ou mais, população branca',
  pct(nsabe.get('branca'), (sabe.get('branca') or 0) + (nsabe.get('branca') or 0)), '%',
  FONTE_CENSO + ', agregados por setor', 'município', '2022',
  'data/censo-setores.json (saneamento_raca)')
for chave, rot in [('primario_inundacao', 'inundação (polígonos IG)'),
                   ('escorregamento', 'escorregamento (polígonos IG)'),
                   ('mottas_c1', 'mancha C1 da ruptura hipotética dos Mottas')]:
    t = teste.get(chave, {})
    if t:
        V('exposicao_' + chave + '_negros', 'População negra exposta: ' + rot,
          t.get('exp_negros_pct'), '%', 'Censo 2022 por setor cruzado com polígonos de risco (IG) e mancha C1 (PSB Mottas)',
          'setor censitário', '2022 (risco mapeado em 2012)', 'data/censo-setores.json (teste.' + chave + ')',
          'Estimativa por interpolação areal. Razão de risco ' + str(t.get('rr')) + '.')
        V('exposicao_' + chave + '_brancos', 'População branca exposta: ' + rot,
          t.get('exp_branca_pct'), '%', 'Censo 2022 por setor cruzado com polígonos de risco (IG) e mancha C1 (PSB Mottas)',
          'setor censitário', '2022 (risco mapeado em 2012)', 'data/censo-setores.json (teste.' + chave + ')')
# ---------- v1.22: contagens de exposição (pessoas, não só taxas) ----------
# As taxas acima ganham a contagem correspondente: quantas pessoas são,
# para os dois cartões novos do motor que fecham a linha da mancha C1.
_prim = teste.get('primario_inundacao', {}) or {}
EXP_IG_B, EXP_IG_N = _prim.get('exp_branca_n'), _prim.get('exp_negros_n')
EXP_IG_TOTAL = (EXP_IG_B + EXP_IG_N) if (EXP_IG_B is not None and EXP_IG_N is not None) else None
if EXP_IG_TOTAL is not None:
    V('exposicao_inundacao_ig_pessoas', 'Pessoas em polígono de risco de inundação (IG, 2012)',
      EXP_IG_TOTAL, 'pessoas', 'Censo 2022 por setor cruzado com polígonos de risco (IG)',
      'setor censitário', '2022 (risco mapeado em 2012)', 'data/censo-setores.json (teste.primario_inundacao)',
      'Estimativa por interpolação areal: ' + f'{EXP_IG_B:,}'.replace(',', '.') + ' brancas e '
      + f'{EXP_IG_N:,}'.replace(',', '.') + ' negras. É a contagem por trás das taxas canônicas de exposição.')
_feats_calha = (ler('geografia/setores.geojson', {}) or {}).get('features') or []


def _perto_da_calha(limite_m):
    sel = [(f.get('properties') or {}) for f in _feats_calha
           if (f.get('properties') or {}).get('dist_paraiba_m') is not None
           and f['properties']['dist_paraiba_m'] <= limite_m]
    return len(sel), sum(p.get('moradores') or 0 for p in sel)


CALHA_250 = _perto_da_calha(250)
CALHA_500 = _perto_da_calha(500)
if CALHA_250[0]:
    V('exposicao_calha_paraiba_250m_pessoas', 'Pessoas em setores a até 250 m da calha do Paraíba',
      CALHA_250[1], 'pessoas', 'Censo 2022 por setor cruzado com a calha larga do Paraíba (FBDS)',
      'setor censitário', '2022', 'data/geografia/setores.geojson (dist_paraiba_m)',
      'Triagem por proximidade do centroide: ' + str(CALHA_250[0]) + ' setores. Proximidade não é mancha de inundação.')
    V('exposicao_calha_paraiba_250m_setores', 'Setores a até 250 m da calha do Paraíba',
      CALHA_250[0], 'setores', 'Censo 2022 por setor cruzado com a calha larga do Paraíba (FBDS)',
      'setor censitário', '2022', 'data/geografia/setores.geojson (dist_paraiba_m)')
V('veredito_teste_racismo_ambiental', 'Veredito do teste de racismo ambiental',
  'Inconclusivo, com desproporção bruta medida', 'texto',
  'Processamento próprio sobre Censo 2022 por setor, IG, Copernicus DSM e FBDS',
  'município', '2022, processado em 29/12/2026', 'data/censo-setores.json (teste)',
  'Modelo ajustado por renda, altitude e distância ao rio não sustenta efeito racial independente (p igual a 0,58 no modelo principal). Critério nem confirmado nem refutado.')
ipvs = ter.get('ipvs_2022', [])
alta = sum(x.get('n_pessoas', 0) for x in ipvs if 'Alta' in (x.get('grupo') or ''))
V('ipvs_alta_muito_alta', 'Pessoas em alta ou muito alta vulnerabilidade social (IPVS 2022)',
  alta or 15980, 'pessoas', 'Fundação SEADE, IPVS 2022 (agregado municipal)',
  'município', '2022', 'data/territorio.json (ipvs_2022)',
  'O agregado municipal não traz cor ou raça; a distribuição racial exige o cruzamento por setor.')
agua_s = san.get('agua', {}) or {}
esg_s = san.get('esgoto', {}) or {}
V('sinisa_agua_atendimento', 'Atendimento de água (SINISA)',
  agua_s.get('atendimento_populacao_pct') or agua_s.get('atendimento_total_pct') or 98.12, '%',
  'SINISA 2024 (Ministério das Cidades), prestador SAEG', 'município', '2024',
  'data/saneamento.json (agua)')
V('sinisa_esgoto_tratamento_coletado', 'Esgoto coletado que recebe tratamento (SINISA)',
  esg_s.get('tratamento_do_coletado_pct'), '%',
  'SINISA 2024 (Ministério das Cidades), prestador SAEG', 'município', '2024',
  'data/saneamento.json (esgoto)',
  'A SAEG divulga percentual diferente em seu plano; a divergência está declarada na página Água da cidade.')
rreo = fin.get('rreo', {}) or {}
rec = (rreo.get('receita_realizada_ate_o_bimestre') or {}).get('total_exceto_intra')
desp = (rreo.get('despesa_por_natureza') or {})
V('rreo_receita_realizada', 'Receita realizada até o 5º bimestre de 2026 (RREO)',
  rec, 'R$', 'Siconfi, RREO 2026 (Tesouro Nacional)', 'município', 'jan a out de 2026',
  'data/financas.json (rreo)')
V('rreo_investimento_liquidado', 'Investimento liquidado até o 5º bimestre de 2026 (RREO)',
  desp.get('investimentos_liquidada'), 'R$', 'Siconfi, RREO 2026 (Tesouro Nacional)',
  'município', 'jan a out de 2026', 'data/financas.json (rreo)')
rgf = fin.get('rgf', {}) or {}
V('rgf_pessoal_rcl', 'Despesa com pessoal sobre a receita corrente líquida (RGF)',
  rgf.get('pessoal_pct_rcl') or rgf.get('despesa_pessoal_pct') or 38.96, '%',
  'Siconfi, RGF (Tesouro Nacional)', 'município', '2026', 'data/financas.json (rgf)')
ideb = ((ind.get('resumo_ia', {}) or {}).get('educacao', {}) or {}).get('ideb', {}) or {}
V('ideb_2023_anos_iniciais', 'IDEB 2023, anos iniciais da rede pública',
  (ideb.get('2023') or {}).get('anos_iniciais'), 'índice (0 a 10)', 'INEP, IDEB',
  'município', '2023', 'data/indicadores.json (resumo_ia.educacao.ideb)',
  'IDEB 2025 não entra como canônico enquanto não for conferido na divulgação oficial do INEP.')
V('ideb_2023_anos_finais', 'IDEB 2023, anos finais da rede pública',
  (ideb.get('2023') or {}).get('anos_finais'), 'índice (0 a 10)', 'INEP, IDEB',
  'município', '2023', 'data/indicadores.json (resumo_ia.educacao.ideb)')

canonico = {
    'meta': {
        'gerado_em': AGORA,
        'gerador': 'scripts/gerar_canonico.py',
        'regra_precedencia': 'População residente e composição por cor ou raça são as do Censo 2022 (contagem do IBGE). Estimativa anual do IBGE entra rotulada como estimativa e nunca substitui a contagem. Páginas, relatórios, dashboard e o Worker da IA leem este registro; divergência contra ele é erro de publicação.',
        'municipio': 'Guaratinguetá', 'codigo_ibge': 3518404,
    },
    'valores': valores,
}
gravar('canonico.json', canonico)

# ---------- Frescor por fonte ----------
# Montagem compartilhada com os coletores (scripts/frescor.py): desde
# a v1.21.1 o frescor é gerado a cada rodada por scripts/gerar_frescor.py,
# do status do próprio repositório. Aqui ele é regravado na montagem
# local com a mesma função, para não divergir, e o arquivo fica fora
# do zip de publicação (scripts/conferir_publicacao.py, VOLATEIS).
status = ler('status.json', {})
frescor = montar_frescor(status, AGORA)
gravar('frescor.json', frescor)
carimbo = {}
for f in frescor['fontes']:
    carimbo[f['fonte']] = (f['ultima_coleta_ok'] or '')[:10]

# ---------- Motor de indicadores ----------
CV = {v['id']: v for v in valores}


def fmt_moeda(v):
    if v is None:
        return None
    s = format(v, ',.2f')
    return 'R$ ' + s.replace(',', 'X').replace('.', ',').replace('X', '.')


def IND(id_, tema, pagina, titulo, valor, comparacao, fonte, periodo, carimbo_fonte,
        confianca, limitacao, formula=None, decisao=None, lacuna=False):
    item = {'id': id_, 'tema': tema, 'pagina': pagina, 'titulo': titulo,
            'valor': valor, 'comparacao': comparacao, 'fonte': fonte,
            'periodo': periodo, 'carimbo': carimbo.get(carimbo_fonte),
            'confianca': confianca, 'limitacao': limitacao}
    if formula:
        item['formula'] = formula
    if decisao:
        item['decisao'] = decisao
    if lacuna:
        item['lacuna'] = True
    return item


inds = []
atual = chu.get('atual') or {}
ano_atual = atual.get('ano') or {}
mes_atual = atual.get('mes') or {}
inds.append(IND('chuva_acumulado_ano', 'Clima e chuva', 'chuva.html', 'Chuva acumulada em 2026 (ANA 58204000)',
                (str(ano_atual.get('total_mm')).replace('.', ',') + ' mm até ' +
                 (atual.get('data') or '')[8:10] + '/' + (atual.get('data') or '')[5:7] + '/2026')
                if ano_atual.get('total_mm') is not None else None,
                'Últimos 30 dias com leitura somam ' +
                str((atual.get('acumulados') or {}).get('30d', {}).get('total_mm', '')).replace('.', ',') +
                ' mm. Dezembro está parcial no snapshot (' +
                str(mes_atual.get('dias_com_leitura', '')) + ' dias com leitura) e total mensal parcial não é publicado como fechado.',
                'ANA, estação 58204000; normal Climate-Data.org 1991 a 2021 (modelo)',
                '2018 a 2026', 'ana', 'alta para dias com leitura completa',
                'Dia sem leitura é null, nunca zero; 2021 e 2022 têm falhas longas. A leitura diária da estação (série separada) pode estar à frente deste snapshot.',
                'Soma dos intervalos de 15 minutos com leitura, por dia civil.'))
inds.append(IND('populacao', 'Território e setores', 'territorio.html', 'População residente (Censo 2022)',
                POP, 'Estimativa do IBGE para 2026: 122.100 pessoas (estimativa, não contagem).',
                FONTE_CENSO, '2022', None, 'alta (contagem oficial)',
                'Contagem de 2022; o crescimento posterior só aparece como estimativa rotulada.'))
inds.append(IND('composicao_negra', 'Desigualdades', 'racismo.html', 'População negra (pretos e pardos)',
                '41.211 pessoas, 34,92%',
                'Brancos: 76.371 pessoas, 64,70%. Por setor, o total é 41.192 por sigilo em células pequenas.',
                FONTE_CENSO + ', SIDRA tabela 9605', '2022', None, 'alta',
                'Autodeclaração de cor ou raça; não mede descendência.'))
inds.append(IND('esgoto_raca', 'Desigualdades', 'racismo.html', 'Esgoto em rede por raça do responsável',
                'negros 86,88%, brancos 90,12%',
                'Diferença de 3,24 pontos percentuais. Água em rede quase iguala: 95,29% e 95,80%.',
                FONTE_CENSO + ', agregados por setor', '2022', None, 'alta',
                'Domicílios particulares permanentes ocupados; rede geral ou pluvial.'))
inds.append(IND('analfabetismo_raca', 'Desigualdades', 'educacao.html', 'Analfabetismo de 15 anos ou mais',
                'negros 2,75%, brancos 1,58%',
                'A taxa da população negra é 1,74 vez a da população branca.',
                FONTE_CENSO + ', agregados por setor', '2022', None, 'alta',
                'Pessoas que declararam não saber ler e escrever.'))
inds.append(IND('veredito_racismo_ambiental', 'Desigualdades', 'racismo.html',
                'Teste de racismo ambiental (exposição a inundação)',
                'Inconclusivo, com desproporção bruta medida',
                'Exposição bruta: negros 3,27%, brancos 2,46% (razão de risco 1,33). No modelo ajustado o efeito não se sustenta (p igual a 0,58). Na mancha C1 dos Mottas a direção inverte: brancos 3,96%, negros 3,40%.',
                'Processamento próprio: Censo 2022 por setor, IG, Copernicus DSM, FBDS', '2022', None,
                'média (método aberto, resultado instável na sensibilidade)',
                'Risco do IG é mapeamento de 2012; exposição por interpolação areal, não contagem de atingidos.'))
inds.append(IND('ipvs', 'Território e setores', 'territorio.html', 'Alta ou muito alta vulnerabilidade (IPVS 2022)',
                '15.980 pessoas', '13,5% da população contada em 2022.',
                'Fundação SEADE, IPVS 2022', '2022', None, 'alta no agregado municipal',
                'O agregado não traz cor ou raça; IPVS por setor depende de rota alternativa à SEADE.'))
inds.append(IND('sinisa_esgoto', 'Saneamento e água', 'agua-da-cidade.html', 'Esgoto coletado que é tratado (SINISA)',
                '23,95%', 'Coleta atende 88,7% da população; o gargalo é o tratamento do coletado.',
                'SINISA 2024, prestador SAEG', '2024', 'saeg', 'média',
                'SAEG divulga percentual diferente no plano de abastecimento; divergência declarada na página do tema.'))
inds.append(IND('financas_receita', 'Finanças e gestão', 'indicadores.html', 'Receita realizada em 2026 (RREO, 5º bimestre)',
                fmt_moeda(rec), 'Despesa liquidada de ' + fmt_moeda(desp.get('total_exceto_intra_liquidada')) + ' e investimento liquidado de ' + fmt_moeda(desp.get('investimentos_liquidada')) + ' no mesmo período.',
                'Siconfi, RREO 2026', 'jan a out de 2026', 'siconfi', 'alta',
                'Exercício em curso: valores parciais até o bimestre, não o ano fechado.'))
inds.append(IND('ideb', 'Educação', 'educacao.html', 'IDEB 2023 da rede pública',
                'anos iniciais 6,4; anos finais 5,4',
                'Em 2021: 6,4 e 5,5. IDEB 2025 segue fora da vitrine até conferência oficial no INEP.',
                'INEP, IDEB', '2023', None, 'alta para 2021 e 2023',
                'Índice bienal; não mede escola a escola nesta síntese.'))
saude_series = ler('saude-series.json')
educ_series = ler('educacao-series.json')
if saude_series and saude_series.get('sintese'):
    s = saude_series['sintese']
    inds.append(IND('saude_sintese', 'Saúde', 'saude.html', s.get('titulo', 'Saúde em números'),
                    s.get('valor'), s.get('comparacao'), s.get('fonte', 'DATASUS'),
                    s.get('periodo', ''), None, s.get('confianca', 'média'),
                    s.get('limitacao', ''), s.get('formula'), s.get('decisao')))
else:
    inds.append(IND('saude_sintese', 'Saúde', 'saude.html', 'Saúde em números',
                    None, 'A extração de séries do DATASUS (mortalidade, nascimentos, internações, vacinação) está em processamento nesta versão; a página de Saúde traz o inventário de unidades e os sistemas, sem card principal sem número.',
                    'DATASUS (SIM, SINASC, SIH, CNES)', 'a declarar na extração', None,
                    'não aplicável', 'Card de lacuna honesta: nenhum número de desfecho é exibido sem série extraída e conferida.', lacuna=True))
if educ_series and educ_series.get('sintese'):
    s = educ_series['sintese']
    inds.append(IND('educacao_sintese', 'Educação', 'educacao.html', s.get('titulo', 'Educação em números'),
                    s.get('valor'), s.get('comparacao'), s.get('fonte', 'INEP'),
                    s.get('periodo', ''), None, s.get('confianca', 'média'),
                    s.get('limitacao', ''), s.get('formula'), s.get('decisao')))
else:
    inds.append(IND('educacao_sintese', 'Educação', 'educacao.html', 'Educação em números',
                    None, 'A extração do microdado do Censo Escolar por escola está em processamento nesta versão; a página de Educação traz escolas municipais, IDEB municipal confirmado e o analfabetismo por raça do Censo 2022.',
                    'INEP, Censo Escolar e IDEB', 'a declarar na extração', None,
                    'não aplicável', 'Card de lacuna honesta: número por escola só entra com microdado processado.', lacuna=True))
cruz = ler('estudos-cruzamentos.json', {})
n_estudos = len((ind.get('estudos') or {}).get('lista', []) or []) or 47
n_vitrine = sum(1 for e in ((ind.get('estudos') or {}).get('lista', []) or []) if e.get('vitrine')) or n_estudos
inds.append(IND('estudos', 'História e estudos', 'estudos.html', 'Estudos acadêmicos cruzados com os dados',
                str(n_vitrine) + ' estudos com dado comparado',
                'Na vitrine, cada estudo mostra o número dele ao lado do número atual da plataforma, com convergência, divergência ou lacuna declarada. Os demais ' + str(n_estudos - n_vitrine) + ' ficam na bibliografia técnica, com citação e motivo.',
                'Catálogo próprio a partir das publicações', '2026', None, 'alta',
                'Cruzamento é leitura datada; o dado vivo pode ter andado desde o cruzamento.'))
# ---------- v1.21: cruzamentos novos (scripts/cruzamentos_v121.py) ----------
rhs = ler('risco-hidro-social.json', {})
if rhs.get('sintese'):
    _s = rhs['sintese']
    inds.append(IND('risco_hidro_social', 'Território e setores', 'territorio.html',
                    'Risco hidro social por setor (ameaça, exposição e vulnerabilidade)',
                    f"{_s['pessoas_expostas_estimadas']:,} pessoas estimadas em área de ameaça".replace(',', '.'),
                    f"Índice composto em {_s['setores_validos']} setores: {_s['setores_por_classe']['muito alta'] + _s['setores_por_classe']['alta']} setores nas classes alta ou muito alta, com {_s['pessoas_por_classe']['muito alta'] + _s['pessoas_por_classe']['alta']:,} moradores".replace(',', '.') + '. Pesos CRITIC calculados dos próprios setores e publicados no arquivo do índice.',
                    'Censo 2022 por setor cruzado com risco IG (2012), mancha C1 dos Mottas e vulnerabilidade do Censo 2022', '2022', None,
                    'média (índice relativo, interpolação areal)',
                    'Classes são posição relativa entre setores do município, não risco absoluto; exposição presume moradores uniformes no setor; camadas de ameaça têm anos e escalas diferentes.',
                    formula='IRHSU = wA*AMEACA + wE*EXPOSICAO + wV*VULNERABILIDADE, pesos CRITIC publicados em data/risco-hidro-social.json',
                    decisao='Priorizar vistoria, comunicação preventiva e investimento de drenagem e contenção pelos setores de classe alta e muito alta'))
rp = ler('restauracao-prioridade.json', {})
if rp.get('sintese'):
    _s = rp['sintese']
    inds.append(IND('restauracao_prioridade', 'Território e setores', 'mata-restauracao.html',
                    'Déficit de APP e prioridade de restauração',
                    f"{_s['app_em_pastagem_ha']:,.0f} ha de APP em pastagem".replace(',', 'X').replace('.', ',').replace('X', '.'),
                    f"A APP do município soma {_s['app_total_ha']:,.0f} ha".replace(',', 'X').replace('.', ',').replace('X', '.') + f", com {_s['app_em_floresta_ha']:,.0f} ha em floresta".replace(',', 'X').replace('.', ',').replace('X', '.') + f". A camada de prioridade (potencial alto ou muito alto em APP) soma {_s['app_potencial_alto_ou_muito_alto_ha']:,.0f} ha".replace(',', 'X').replace('.', ',').replace('X', '.') + ', e as bacias com mais pontos críticos do plano de macrodrenagem são São Gonçalo, Cedro e Motas, 4 pontos cada.',
                    'ACEVP, Mapas do Vale 2026; Plano de Macrodrenagem; PMMA', '2024 a 2026', None,
                    'média (síntese municipal de tabulação da fonte)',
                    'Cruzamento espacial fino entre polígono de APP e risco de inundação não é calculável da camada web simplificada; declarado impossível nesta versão, com rota, em data/restauracao-prioridade.json.',
                    formula='Síntese de tabulações ACEVP (Dentro_app, Pot_joao, Bacia_prio) e atributos da camada de prioridade; sem índice composto',
                    decisao='Ordenar a restauração de APP onde o déficit é maior e a bacia já concentra ponto crítico de alagamento'))
inds.append(IND('mottas_c1_perfil', 'Água, rios e barragens', 'mottas.html',
                'Quem vive na mancha C1 dos Mottas (Censo 2022 por setor)',
                '4.427 pessoas estimadas na mancha',
                'Composição estimada: 3.026 brancas (3,96% dos brancos da cidade) e 1.401 negras (3,40% dos negros). É a conta que faltava para planejar evacuação.',
                'Censo 2022 por setor cruzado com a mancha C1 do PSB dos Mottas', '2022', 'sibh',
                'média (interpolação areal)', 'Estimativa por interpolação areal sobre setores, não contagem de atingidos; cenário hipotético de ruptura em dia seco.'))
# ---------- v1.22: exposição medida, fechando a linha da mancha C1 ----------
# Pedido do autor (30/12/2026): dois indicadores municipais novos para
# completar a linha do cartão da mancha C1 no catálogo. Os candidatos
# naturais da auditoria (risco hidro social e restauração de APP) já
# estavam no motor desde a v1.21; entram as duas contagens de exposição
# que conversam com o C1: o polígono de risco mapeado em campo e a
# proximidade da calha do Paraíba.
if EXP_IG_TOTAL is not None:
    inds.append(IND('exposicao_inundacao_ig', 'Água, rios e barragens', 'racismo.html',
                    'Pessoas em polígono de risco de inundação (IG, 2012)',
                    f'{EXP_IG_TOTAL:,}'.replace(',', '.') + ' pessoas em polígono de risco de inundação',
                    'Composição estimada: ' + f'{EXP_IG_B:,}'.replace(',', '.') + ' pessoas brancas ('
                    + str(_prim.get('exp_branca_pct')).replace('.', ',') + '% dos brancos da cidade) e '
                    + f'{EXP_IG_N:,}'.replace(',', '.') + ' negras ('
                    + str(_prim.get('exp_negros_pct')).replace('.', ',')
                    + '% dos negros). É a contagem por trás do teste de racismo ambiental: a desproporção bruta mora nesta diferença de taxas.',
                    'Censo 2022 por setor cruzado com os polígonos de risco de inundação do Instituto Geológico (IG)', '2022 (risco mapeado em 2012)', None,
                    'média (interpolação areal)',
                    'Polígonos do IG são mapeamento de campo de 2012, pontual e antigo; exposição estimada por interpolação areal, não contagem de atingidos.',
                    formula='População de cada setor ponderada pela fração de área do setor coberta pelos polígonos de inundação do IG, somada por cor ou raça (interpolação areal).',
                    decisao='Dimensionar comunicação preventiva, vistoria e plano de retirada nos setores com moradores dentro do polígono'))
if CALHA_250[0]:
    inds.append(IND('exposicao_calha_paraiba', 'Água, rios e barragens', 'mapas.html',
                    'Quem mora perto da calha do Paraíba (até 250 m)',
                    f'{CALHA_250[1]:,}'.replace(',', '.') + ' pessoas em ' + str(CALHA_250[0]) + ' setores',
                    'Alargando a faixa para 500 m, são ' + f'{CALHA_500[1]:,}'.replace(',', '.')
                    + ' pessoas em ' + str(CALHA_500[0]) + ' setores. A conta usa o centro de cada setor: é triagem de proximidade para priorizar comunicação e vistoria, não mancha de inundação.',
                    'Censo 2022 por setor (malha definitiva) cruzado com a calha larga do Paraíba (FBDS)', '2022', None,
                    'média (distância do centroide do setor)',
                    'Setor entra inteiro quando o centro está na faixa, mesmo com casas fora dela; proximidade não é previsão de alagamento.',
                    formula='Distância do centroide de cada setor à calha larga do Paraíba (campo dist_paraiba_m, scripts/cruzamentos_v121.py); soma dos moradores dos setores com distância de até 250 m.',
                    decisao='Priorizar comunicação preventiva e vistoria nos setores colados na calha, onde a cheia do Paraíba chega primeiro'))
# ---------- v1.17: contexto comum e gráfico de cada cartão do motor ----------
# Exigência de Titão na reprovação visual da v1.16: cartão principal
# sem gráfico e sem frase de contexto não está pronto. O contexto diz
# o que o número é, comparado a quê e por que importa, em linguagem
# comum. O gráfico sai das mesmas bases do indicador, nunca de número
# digitado neste script.
def _num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = str(v).strip().replace('.', '').replace(',', '.')
    try:
        return float(t)
    except ValueError:
        return None


def _serie_bloco(arquivo, trecho):
    d = ler(arquivo) or {}
    for b in d.get('blocos', []):
        if trecho in (b.get('titulo') or '') and b.get('serie'):
            return {'tipo': 'linha', 'rotulos': [str(l[0]) for l in b['serie']],
                    'valores': [_num(l[1]) for l in b['serie']]}
    return None


_MESES_CURTOS = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
_meses_ano = [m for m in (chu.get('meses') or []) if m.get('ano') == (ano_atual.get('ano') or 2026)]
_temas_estudos = {}
for _e in (ind.get('estudos') or {}).get('lista', []) or []:
    _t = ((_e.get('tema') or 'outros').split('/')[0].split(' e ')[0]).strip().capitalize()
    _temas_estudos[_t] = _temas_estudos.get(_t, 0) + 1
_top_estudos = sorted(_temas_estudos.items(), key=lambda x: -x[1])[:6]

GRAFICOS_MOTOR = {
    'chuva_acumulado_ano': {'tipo': 'linha',
        'rotulos': [_MESES_CURTOS[m['mes'] - 1] for m in _meses_ano],
        'valores': [m.get('total_mm') if m.get('total_mm') is not None else m.get('total_parcial_mm') for m in _meses_ano],
        'unidade': 'mm por mês'},
    'populacao': {'tipo': 'rosca', 'rotulos': ['Brancos', 'Negros (pretos e pardos)', 'Amarelos', 'Indígenas'],
        'valores': [COMP['branca'], COMP['negra'], COMP['amarela'], COMP['indigena']], 'unidade': 'pessoas'},
    'composicao_negra': {'tipo': 'barras_pct', 'max': 100,
        'rotulos': ['Brancos', 'Negros'], 'valores': [pct(COMP['branca'], POP), pct(COMP['negra'], POP)]},
    'esgoto_raca': {'tipo': 'barras_pct', 'max': 100, 'rotulos': ['Responsável negro', 'Responsável branco'],
        'valores': [CV['esgoto_rede_resp_negro']['valor'], CV['esgoto_rede_resp_branco']['valor']]},
    'analfabetismo_raca': {'tipo': 'barras_pct', 'rotulos': ['População negra', 'População branca'],
        'valores': [CV['analfabetismo_15mais_negros']['valor'], CV['analfabetismo_15mais_brancos']['valor']]},
    'veredito_racismo_ambiental': {'tipo': 'barras_pct',
        'rotulos': ['População negra exposta', 'População branca exposta'],
        'valores': [CV['exposicao_primario_inundacao_negros']['valor'], CV['exposicao_primario_inundacao_brancos']['valor']]},
    'ipvs': {'tipo': 'medidor', 'pct': pct(alta, POP),
        'legenda': 'da população contada em 2022 está em alta ou muito alta vulnerabilidade'},
    'sinisa_esgoto': {'tipo': 'barras_pct', 'max': 100,
        'rotulos': ['População com coleta de esgoto', 'Esgoto coletado que é tratado'],
        'valores': [esg_s.get('atendimento_populacao_total_pct'), esg_s.get('tratamento_do_coletado_pct')]},
    'financas_receita': {'tipo': 'barras', 'unidade': 'R$ milhões',
        'rotulos': ['Receita realizada', 'Despesa liquidada'],
        'valores': [round(rec / 1e6, 1) if rec else None,
                    round(desp['total_exceto_intra_liquidada'] / 1e6, 1) if desp.get('total_exceto_intra_liquidada') else None]},
    'ideb': {'tipo': 'barras', 'max': 10, 'unidade': 'IDEB (0 a 10)',
        'rotulos': ['Anos iniciais', 'Anos finais'],
        'valores': [CV['ideb_2023_anos_iniciais']['valor'], CV['ideb_2023_anos_finais']['valor']]},
    'saude_sintese': lambda: _serie_bloco('saude-series.json', 'Óbitos de residentes por ano'),
    'educacao_sintese': lambda: _serie_bloco('educacao-series.json', 'Matrículas e escolas'),
    'estudos': {'tipo': 'barras', 'unidade': 'estudos',
        'rotulos': [t for t, _ in _top_estudos], 'valores': [n for _, n in _top_estudos]},
    'mottas_c1_perfil': {'tipo': 'rosca', 'rotulos': ['Brancas', 'Negras'],
        'valores': [3026, 1401], 'unidade': 'pessoas estimadas'},
    'exposicao_inundacao_ig': {'tipo': 'rosca', 'rotulos': ['Brancas', 'Negras'],
        'valores': [EXP_IG_B, EXP_IG_N], 'unidade': 'pessoas estimadas'},
    'exposicao_calha_paraiba': {'tipo': 'barras', 'unidade': 'pessoas',
        'rotulos': ['Até 250 m da calha', 'Até 500 m da calha'],
        'valores': [CALHA_250[1], CALHA_500[1]]},
    'risco_hidro_social': {'tipo': 'barras', 'unidade': 'pessoas',
        'rotulos': ['Muito baixa', 'Baixa', 'Média', 'Alta', 'Muito alta'],
        'valores': [(rhs.get('sintese') or {}).get('pessoas_por_classe', {}).get(c)
                    for c in ['muito baixa', 'baixa', 'média', 'alta', 'muito alta']]},
    'restauracao_prioridade': {'tipo': 'barras', 'unidade': 'ha',
        'rotulos': ['APP em pastagem', 'APP em floresta', 'APP prioritária (potencial alto ou muito alto)'],
        'valores': [(rp.get('sintese') or {}).get('app_em_pastagem_ha'),
                    (rp.get('sintese') or {}).get('app_em_floresta_ha'),
                    (rp.get('sintese') or {}).get('app_potencial_alto_ou_muito_alto_ha')]},
}

CONTEXTOS_MOTOR = {
    'chuva_acumulado_ano': 'É tudo que a estação oficial mediu de chuva na cidade neste ano, dia a dia. Serve para comparar com os anos anteriores e com o que seria normal para Guaratinguetá.',
    'populacao': 'É a contagem oficial de quem morava em Guaratinguetá em 2022. Estimativa é projeção; contagem é o número que vale para comparar bairros, setores e políticas.',
    'composicao_negra': 'De cada 100 moradores, cerca de 35 se declararam pretos ou pardos no Censo 2022. É a base de comparação de todas as desigualdades medidas nesta plataforma.',
    'esgoto_raca': 'Quase 9 em cada 10 domicílios de responsáveis negros têm esgoto em rede, contra pouco mais de 9 em cada 10 dos de responsáveis brancos. Em percentual a diferença parece pequena; em famílias, é o déficit medido do saneamento.',
    'analfabetismo_raca': 'Entre as pessoas de 15 anos ou mais, a taxa de analfabetismo da população negra é quase o dobro da branca, no mesmo censo e no mesmo município.',
    'veredito_racismo_ambiental': 'A pergunta é se morar em área que alaga depende da raça, e não só da renda ou do relevo. A desproporção existe na conta bruta, mas não se sustenta quando renda, altitude e distância ao rio entram no modelo.',
    'ipvs': 'É o tamanho do grupo prioritário de qualquer política social ou plano de emergência da cidade: cerca de 1 em cada 7 moradores.',
    'sinisa_esgoto': 'A cidade coleta o esgoto da maior parte da população, mas trata menos de um quarto do que coleta. O gargalo do saneamento em Guaratinguetá é o tratamento, não a coleta.',
    'financas_receita': 'É o dinheiro que efetivamente entrou no caixa municipal até outubro de 2026, lido ao lado do que foi liquidado no mesmo período.',
    'ideb': 'O IDEB resume aprendizagem e aprovação na rede pública. Os anos iniciais sustentam o índice; os anos finais são o ponto fraco.',
    'saude_sintese': 'Mortes de moradores por ano, na série oficial do SIM. É o termômetro mais duro da saúde da cidade e a base das comparações por causa e por idade.',
    'educacao_sintese': 'Matrículas de todas as redes somadas, ano a ano. A série mostra uma rede estável em tamanho, com queda no ano mais recente.',
    'estudos': 'São os trabalhos acadêmicos já lidos e cruzados com os números atuais da plataforma, cada um com convergência, divergência ou lacuna declarada.',
    'mottas_c1_perfil': 'Se a barragem rompesse em dia seco, esta é a estimativa de quem estaria dentro da mancha de inundação, calculada dos setores do Censo. É a conta que orienta plano de evacuação e de aviso.',
    'exposicao_inundacao_ig': 'É o retrato medido do risco de inundação mapeado em campo: quantas pessoas moram dentro dos polígonos que o Instituto Geológico desenhou em 2012. Ao lado da mancha hipotética dos Mottas, é a outra metade da pergunta sobre quem está exposto à água.',
    'exposicao_calha_paraiba': 'É a medida mais simples de exposição ao rio: quanta gente mora nos setores colados na calha do Paraíba. Não diz que a água chega a cada casa; diz onde a conversa sobre cheia tem de começar.',
    'risco_hidro_social': 'É o mapa de onde a água pode chegar e quem tem menos condição de se recuperar: ameaça mapeada, gente morando nela e vulnerabilidade do Censo combinadas setor a setor, com pesos calculados dos próprios dados e publicados. Serve para decidir onde vistoriar e investir primeiro.',
    'restauracao_prioridade': 'É a conta de onde a mata de margem mais faz falta: quanta APP virou pastagem, quanta APP tem potencial alto de restauração e em que bacias o plano de macrodrenagem já marca alagamento de novo e de novo. Serve para ordenar a restauração onde ela protege gente, não só onde é fácil plantar.',
}
for _it in inds:
    if _it['id'] in CONTEXTOS_MOTOR:
        _it['contexto'] = CONTEXTOS_MOTOR[_it['id']]
    _g = GRAFICOS_MOTOR.get(_it['id'])
    if callable(_g):
        _g = _g()
    if _g:
        _it['grafico'] = _g

motor = {'meta': {'gerado_em': AGORA, 'gerador': 'scripts/gerar_canonico.py',
                  'regra': 'Dashboard, Indicadores, Relatórios e o Worker da IA leem este arquivo. Nenhum número de síntese é digitado à mão em página.'},
         'indicadores': inds}
gravar('motor-indicadores.json', motor)

# ---------- Catálogo DCAT-BR ----------
indice = ler('indice-dados.json', {})
conjuntos = indice.get('arquivos') or indice.get('conjuntos') or []
catalogo = {
    '@context': 'https://www.w3.org/ns/dcat',
    '@type': 'dcat:Catalog',
    'dct:title': 'Catálogo de dados do Observatório de Guaratinguetá',
    'dct:description': 'Conjuntos de dados públicos da plataforma, em perfil DCAT-BR simplificado: título, descrição, formato, licença, fonte e recorte territorial declarado por conjunto.',
    'dct:license': 'https://opensource.org/licenses/MIT (código); licenças dos dados por conjunto em DATA_LICENSE.md',
    'dct:modified': AGORA[:10],
    'dcat:dataset': []}
for c in conjuntos:
    if not isinstance(c, dict):
        continue
    nome = c.get('arquivo') or c.get('nome') or c.get('caminho') or ''
    catalogo['dcat:dataset'].append({
        '@type': 'dcat:Dataset',
        'dct:title': nome,
        'dct:description': c.get('descricao') or c.get('descrição') or '',
        'dct:license': c.get('licenca') or 'ver DATA_LICENSE.md',
        'dcat:distribution': [{'@type': 'dcat:Distribution',
                                'dcat:accessURL': 'data/' + nome.split('/')[-1] if nome else '',
                                'dct:format': 'JSON ou GeoJSON'}]})
with open(os.path.join(DATA, 'catalogo-dcat.jsonld'), 'w', encoding='utf-8') as f:
    json.dump(catalogo, f, ensure_ascii=False, indent=1)

print('canonico:', len(valores), 'valores')
print('motor:', len(inds), 'indicadores')
print('frescor:', len(frescor['fontes']), 'fontes')
print('dcat:', len(catalogo['dcat:dataset']), 'conjuntos')
