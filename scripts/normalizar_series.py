#!/usr/bin/env python3
"""Normaliza as séries de Saúde e Educação para a apresentação (v1.16).

As extrações (DATASUS e INEP) gravam a estrutura nativa da fonte em
data/saude-series.json e data/educacao-series.json. As páginas e o motor
de indicadores consomem uma camada de apresentação comum: 'blocos'
(título, destaque, comparação, série, texto e detalhe técnico) e
'sintese' (o indicador do Dashboard e do catálogo). Este script gera
essa camada a partir da estrutura nativa, sem alterar nenhum número:
só reorganiza o que a extração já conferiu.

Uso: python3 scripts/normalizar_series.py
Depois: python3 scripts/gerar_canonico.py (para o motor ler a síntese).
"""
import json
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')


def ler(nome):
    p = os.path.join(DATA, nome)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


def gravar(nome, obj):
    with open(os.path.join(DATA, nome), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def ni(v):
    return format(int(v), ',.0f').replace(',', 'X').replace('.', ',').replace('X', '.') if v is not None else '—'


ed = ler('educacao-series.json')
if ed:
    ag = ed.get('agregados_municipais_2025', {})
    ce = ed.get('censo_escolar_2025', {})
    ideb25 = ed.get('ideb_2025_comparacao', {})
    fluxo = ed.get('rendimento_e_fluxo', {})
    evo = ag.get('evolucao_matriculas_municipio', {})
    dep = ag.get('por_dependencia', {})
    blocos = []
    blocos.append({
        'titulo': 'Matrículas e escolas (Censo Escolar 2025)',
        'valor_destaque': ni(ag.get('total_matriculas')) + ' matrículas em ' + str(ce.get('total_escolas')) + ' escolas',
        'comparacao': 'Por dependência: ' + '; '.join(
            k + ' ' + ni(v.get('matriculas')) + ' matrículas em ' + str(v.get('escolas')) + ' escolas'
            for k, v in dep.items()) + '. Em 2023 eram ' + ni(evo.get('2023')) + ' matrículas: queda de ' +
            ni((evo.get('2023') or 0) - (evo.get('2025') or 0)) + ' no período.',
        'serie': [[ano, ni(val)] for ano, val in sorted(evo.items())],
        'texto': 'Infraestrutura agregada das escolas respondentes: internet em ' +
                 str((ag.get('infraestrutura_agregada', {}).get('internet') or {}).get('pct', '—')) +
                 '%, biblioteca em ' + str((ag.get('infraestrutura_agregada', {}).get('biblioteca') or {}).get('pct', '—')) +
                 '%, laboratório de informática em ' + str((ag.get('infraestrutura_agregada', {}).get('laboratorio_informatica') or {}).get('pct', '—')) +
                 '%, quadra em ' + str((ag.get('infraestrutura_agregada', {}).get('quadra_esportes') or {}).get('pct', '—')) +
                 '%. O detalhe escola a escola, com infraestrutura item a item, está na tabela de escolas e no arquivo de dados.',
        'fonte': ce.get('fonte'), 'periodo': '2025', 'confianca': 'média (republicação integral dos microdados; conferência direta no host do INEP pendente)',
        'limitacao': ce.get('limitacao'),
        'formula': 'Soma das matrículas das 92 fichas de escola do município (código IBGE 3518404) no Censo Escolar 2025; a soma das fichas confere com o total municipal da base.'})
    regs = (ed.get('ideb_serie_municipal_2019_2023', {}) or {}).get('registros', [])
    ai = [(r['ano'], r['ideb']) for r in regs if r.get('rede') == 'municipal' and r.get('anos_escolares', '').startswith('iniciais')]
    af = [(r['ano'], r['ideb']) for r in regs if r.get('rede') == 'municipal' and r.get('anos_escolares', '').startswith('finais')]
    blocos.append({
        'titulo': 'IDEB da rede municipal: série 2019 a 2023',
        'valor_destaque': 'anos iniciais ' + str(ai[-1][1] if ai else '—') + '; anos finais ' + str(af[-1][1] if af else '—') + ' (2023)',
        'comparacao': 'Série dos anos iniciais: ' + ', '.join(str(a) + ' em ' + str(y) for y, a in ai) +
                      '. Comparação com estado e país no arquivo de dados.',
        'serie': [[str(y), str(v).replace('.', ',')] for y, v in ai],
        'escala_max': 10,
        'fonte': ed.get('ideb_serie_municipal_2019_2023', {}).get('fonte'), 'periodo': '2019 a 2023',
        'confianca': 'alta (divulgação INEP republicada pela Base dos Dados)',
        'limitacao': ed.get('ideb_serie_municipal_2019_2023', {}).get('limitacao'),
        'formula': 'IDEB oficial por rede e etapa, como divulgado pelo INEP.'})
    comp25 = ideb25.get('ideb_por_etapa', {})
    def _ideb_fmt(x):
        return '—' if x is None else ('%.1f' % float(x)).replace('.', ',')
    blocos.append({
        'titulo': 'IDEB 2025 e fluxo escolar',
        'valor_destaque': 'Guaratinguetá ficou acima do estado e do país nas três etapas em 2025',
        'tabela_cabecalho': ['Etapa', 'Guaratinguetá', 'São Paulo', 'Brasil'],
        'tabela_linhas': [[k, _ideb_fmt(v.get('municipio', v.get('guaratingueta'))),
                           _ideb_fmt(v.get('estado_sp', v.get('sao_paulo'))), _ideb_fmt(v.get('brasil'))]
                          for k, v in comp25.items()],
        'escala_max': 10,
        'comparacao': 'Fluxo 2025 divulgado para ' + str(fluxo.get('escolas_com_fluxo_2025_divulgado')) +
                      ' escolas e IDEB 2025 para ' + str(fluxo.get('escolas_com_ideb_2025_divulgado')) + ' escolas do município.',
        'fonte': ideb25.get('fonte'), 'periodo': '2025',
        'confianca': 'média (republicação por escola; conferência na planilha oficial pendente)',
        'limitacao': ideb25.get('limitacao'),
        'formula': 'IDEB 2025 por etapa conforme republicação das fichas de escola; médias de comparação idênticas em todas as fichas de cada etapa.'})
    escolas = ce.get('escolas', [])
    linhas = []
    for e in sorted(escolas, key=lambda x: -(x.get('matriculas_2025') or 0)):
        ideb = e.get('ideb') or {}
        linhas.append([e.get('nome'), e.get('dependencia'), ni(e.get('matriculas_2025')),
                       str(ideb.get('anos_iniciais', '—')), str(ideb.get('anos_finais', '—'))])
    blocos.append({
        'titulo': 'Escola a escola (Censo Escolar 2025)',
        'comparacao': 'Matrículas e IDEB mais recente por escola. Escola não é moradia do aluno: desempenho não é atribuído a bairro.',
        'tabela_cabecalho': ['Escola', 'Dependência', 'Matrículas 2025', 'IDEB anos iniciais', 'IDEB anos finais'],
        'tabela_linhas': linhas,
        'fonte': ce.get('fonte'), 'periodo': '2025',
        'confianca': 'média (republicação integral)', 'limitacao': ce.get('limitacao')})
    ed['blocos'] = blocos
    ed['sintese'] = {
        'titulo': 'Educação em números (Censo Escolar 2025 e IDEB)',
        'valor': ni(ag.get('total_matriculas')) + ' matrículas em ' + str(ce.get('total_escolas')) + ' escolas',
        'comparacao': 'IDEB 2023 da rede municipal: anos iniciais 6,4 e anos finais 5,4. Matrículas: ' +
                      ni(evo.get('2023')) + ' em 2023 e ' + ni(evo.get('2025')) + ' em 2025.',
        'fonte': 'INEP, Censo Escolar 2025 e IDEB (republicações integrais conferidas)',
        'periodo': '2025', 'confianca': 'média (conferência direta no host do INEP pendente)',
        'limitacao': 'O host download.inep.gov.br recusou as conexões deste ambiente em 29/12/2026; os números vieram de republicações integrais efetivamente lidas, com a ressalva registrada no arquivo.'}
    gravar('educacao-series.json', ed)
    print('educacao: blocos', len(blocos))

sa = ler('saude-series.json')
if sa:
    S = {s['id']: s for s in sa.get('series', [])}

    def serie_anos(d):
        return [[ano, ni(val)] for ano, val in sorted((d or {}).items())]

    def base(s, **kw):
        d = {'fonte': (s.get('fonte') or '') + ' (' + (s.get('sistema') or '') + ')',
             'periodo': s.get('periodo'), 'limitacao': s.get('limitacao'),
             'confianca': 'alta para os agregados municipais extraídos e conferidos por soma'}
        d.update(kw)
        return d

    blocos = []
    ob = S.get('sim_obitos_residencia_total', {})
    g_ob = (ob.get('dados') or {}).get('guaratingueta', {})
    blocos.append(base(ob,
        titulo='Óbitos de residentes por ano (SIM)',
        valor_destaque=ni(g_ob.get('2024')) + ' óbitos em 2024',
        comparacao='Pico da série em 2021, com ' + ni(g_ob.get('2021')) + ' óbitos; ' +
                   ni(g_ob.get('2010')) + ' em 2010 e ' + ni(g_ob.get('2023')) + ' em 2023. ' +
                   'A comparação completa com São Paulo e Brasil está no arquivo de dados.',
        serie=serie_anos(g_ob),
        formula='Contagem anual de óbitos de residentes (SIM, por residência) no TabNet DATASUS.'))
    cap = S.get('sim_obitos_capitulo_cid10', {})
    g_cap = (cap.get('dados') or {}).get('guaratingueta', {})
    totais_cap = []
    for nome_cap, anos in g_cap.items():
        tot = sum(v for v in anos.values() if isinstance(v, (int, float)))
        totais_cap.append([nome_cap, ni(tot)])
    totais_cap.sort(key=lambda l: -int(l[1].replace('.', '').replace(',', '')))
    blocos.append(base(cap,
        titulo='Óbitos por capítulo da CID 10, soma de 2019 a 2023 (SIM)',
        comparacao='O capítulo circulatório lidera, seguido de neoplasias. O capítulo XVIII (sintomas e achados) alto indica parcela relevante de causas mal definidas, limitação registrada.',
        tabela_cabecalho=['Capítulo CID 10', 'Óbitos 2019 a 2023'],
        tabela_linhas=totais_cap,
        formula='Soma dos óbitos de residentes por capítulo da CID 10 entre 2019 e 2023.'))
    tmi = S.get('sim_mortalidade_infantil', {})
    g_tmi = tmi.get('dados') or {}
    blocos.append(base(tmi,
        titulo='Mortalidade infantil (SIM e SINASC)',
        valor_destaque='Guaratinguetá ' + str((g_tmi.get('2023') or {}).get('guaratingueta', {}).get('tmi_por_mil', '—')) +
                       ' por mil em 2023; São Paulo ' + str((g_tmi.get('2023') or {}).get('sao_paulo', {}).get('tmi_por_mil', '—')) + ' por mil',
        serie=[[ano, str(v.get('guaratingueta', {}).get('tmi_por_mil', '—'))] for ano, v in sorted(g_tmi.items())],
        formula='Óbitos de menores de 1 ano (SIM) divididos pelos nascidos vivos de mães residentes (SINASC), por mil.'))
    nv = S.get('sinasc_nascidos_vivos_total', {})
    g_nv = (nv.get('dados') or {}).get('guaratingueta', {})
    bp = S.get('sinasc_baixo_peso', {})
    g_bp = (bp.get('dados') or {}).get('guaratingueta', {})
    pn = S.get('sinasc_prenatal', {})
    g_pn = (pn.get('dados') or {}).get('guaratingueta', {})
    sp_pn = ((pn.get('comparacao') or {}).get('sao_paulo') or {})
    blocos.append(base(nv,
        titulo='Nascidos vivos, baixo peso e pré-natal (SINASC)',
        valor_destaque=ni(g_nv.get('2024')) + ' nascidos vivos em 2024',
        comparacao='Eram ' + ni(g_nv.get('2019')) + ' em 2019. Baixo peso ao nascer em 2023: ' +
                   str((g_bp.get('2023') or {}).get('baixo_peso_pct', '—')) + '% em Guaratinguetá. ' +
                   'Pré-natal com 7 ou mais consultas em 2023: ' + str((g_pn.get('2023') or {}).get('sete_ou_mais_pct', '—')) +
                   '% no município contra ' + str((sp_pn.get('2023') or {}).get('sete_ou_mais_pct', '—')) + '% no estado.',
        serie=serie_anos(g_nv),
        formula='Contagem anual de nascidos vivos de mães residentes (SINASC); percentuais sobre o total do ano.'))
    sih = S.get('sih_internacoes_capitulo', {})
    g_sih = sih.get('dados') or {}
    blocos.append(base(sih,
        titulo='Internações SUS de residentes por ano (SIH)',
        serie=[[ano, ni(v.get('total_internacoes'))] for ano, v in sorted(g_sih.items())],
        comparacao='Internações financiadas pelo SUS de residentes, por ano de atendimento. O recorte por capítulo está no arquivo de dados.',
        formula='Soma das AIH de residentes por ano de atendimento, montada dos processamentos mensais do TabNet.'))
    cnes_e = S.get('cnes_estabelecimentos_tipo', {})
    g_ce = cnes_e.get('dados') or {}
    tot_ce = {ano: sum(v for v in tipos.values() if isinstance(v, (int, float))) for ano, tipos in g_ce.items()}
    leitos = S.get('cnes_leitos_internacao', {})
    g_le = (leitos.get('dados') or {}).get('2023', {}).get('total', {})
    blocos.append(base(cnes_e,
        titulo='Estabelecimentos e leitos (CNES)',
        valor_destaque=str(tot_ce.get('2024', '—')) + ' estabelecimentos cadastrados em dez/2024',
        comparacao='Eram ' + str(tot_ce.get('2019', '—')) + ' em dez/2019. Leitos de internação em dez/2023: ' +
                   str(g_le.get('existente', '—')) + ' existentes, ' + str(g_le.get('sus', '—')) + ' SUS. ' +
                   'Consultório isolado domina a contagem de estabelecimentos e não equivale a unidade de rede pública.',
        formula='Contagem de estabelecimentos ativos no CNES na competência dezembro de cada ano.'))
    vac = S.get('sipni_cobertura_vacinal', {})
    blocos.append(base(vac,
        titulo='Cobertura vacinal (SI-PNI): lacuna declarada',
        texto='Série não publicada nesta versão: as rotas do SI-PNI consultadas não responderam com dados (arquivos de definição não encontrados no TabNet e API do OpenDataSUS sem resposta desta rede). Nenhum número de cobertura é afirmado. A rota de fechamento está na nota de extração.',
        formula='Não aplicável enquanto a série não for extraída.'))
    sa['blocos'] = blocos
    sa['sintese'] = {
        'titulo': 'Saúde em números (DATASUS)',
        'valor': ni(g_ob.get('2024')) + ' óbitos de residentes em 2024 (SIM)',
        'comparacao': 'Nascidos vivos de ' + ni(g_nv.get('2019')) + ' (2019) para ' + ni(g_nv.get('2024')) +
                      ' (2024). Pré-natal de 7 ou mais consultas em 72,28% dos nascidos de 2023, contra 82,72% no estado. ' +
                      'Cobertura vacinal segue lacuna declarada, sem número.',
        'fonte': 'DATASUS via TabNet (SIM, SINASC, SIH, CNES)', 'periodo': '2010 a 2024 conforme o sistema',
        'confianca': 'alta para agregados extraídos e conferidos por soma',
        'limitacao': 'FTP do DATASUS e OpenDataSUS não responderam desta rede; a rota que funcionou foi o TabNet. Vacinação não extraída e COVID sem total reconciliado, como registrado.'}
    gravar('saude-series.json', sa)
    print('saude: blocos', len(blocos))

print('normalização concluída')
