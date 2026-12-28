#!/usr/bin/env python3
"""Pipeline de finanças: data/financas.json a partir do histórico.

Finalidade: acabar com a foto congelada da v1.5 (auditoria 28/12/2026,
item 3): nenhum script gerava financas.json e as chaves eram fixas por
bimestre (rreo_2026_5o_bimestre). Aqui a estrutura é genérica —
rreo/rgf/dca são sempre o período mais recente presente no histórico,
com exercicio/periodo/rotulo dentro do bloco; quando o 6º bimestre
entrar no Siconfi, a tela anda sozinha.

Entradas (sem rede, só transforma):
- data/historico/siconfi.json (RREO/RGF/DCA, id_ente 3518404);
- data/historico/bcb.json (IPCA 433, Selic meta 432);
- data/historico/referencias.json, bloco ibge_financas (população
  estimada SIDRA 6579 e PIB municipal SIDRA 5938, captura datada —
  atualização manual/anual, como o resto das referências).
Saída: dict do financas.json (quem grava é gerar_snapshots.py, com a
trava de monotonicidade) ou None se faltar a base Siconfi/BCB.

Nada inventado: campo sem registro correspondente no histórico sai
null e entra em meta.lacunas com o motivo. É o caso hoje de
rcl_ajustada_*/resultado_primario/nominal do RREO: vivem nos Anexos
03/06, que o coletor mensal passou a consultar na v1.6 — até a
primeira coleta com eles, lacuna declarada, nunca número copiado da
foto antiga. rcl_12m sai do Anexo 03 quando existir; sem ele, é
derivada rotulada da receita corrente de 12 meses (correntes até o
bimestre + o trecho final do exercício anterior), que conferiu ao
centavo com o Anexo 03 na captura de 28/12/2026
(586.635.564,14 + 119.797.518,19 = 706.433.082,33).

Siconfi enxuto: registro_usado() é o filtro único do histórico —
só as contas/colunas que este pipeline (e a auditoria dos números da
tela) usa. O coletor mensal aplica o filtro ao gravar, para o arquivo
não voltar aos 2,7 MB / 13.140 registros da v1.5; o corte aplicado ao
arquivo existente está documentado em meta.corte do próprio
historico/siconfi.json e no relatório da v1.6. Períodos antigos das
contas usadas são mantidos (auditoria e derivação de 12 meses).
"""
import re

MESES_BIMESTRE = {1: 'jan–fev', 2: 'mar–abr', 3: 'mai–jun',
                  4: 'jul–ago', 5: 'set–out', 6: 'nov–dez'}
MESES_QUADRIMESTRE = {1: 'jan–abr', 2: 'mai–ago', 3: 'set–dez'}

# Funções de governo (classificação funcional, nível função). Subfunções
# do Anexo 02 (Atenção Básica, Ensino Fundamental...) não entram: a
# tela mostra despesa por função, e somar os dois níveis duplicaria.
FUNCOES = [
    'Legislativa', 'Judiciária', 'Essencial à Justiça', 'Administração',
    'Defesa Nacional', 'Segurança Pública', 'Relações Exteriores',
    'Assistência Social', 'Previdência Social', 'Saúde', 'Trabalho',
    'Educação', 'Cultura', 'Direitos da Cidadania', 'Urbanismo',
    'Habitação', 'Saneamento', 'Gestão Ambiental',
    'Ciência e Tecnologia', 'Agricultura', 'Organização Agrária',
    'Indústria', 'Comércio e Serviços', 'Comunicações', 'Energia',
    'Transporte', 'Desporto e Lazer', 'Encargos Especiais',
]

COL_ATE_BIMESTRE = 'Até o Bimestre (c)'
COL_PREVISAO_ATUALIZADA = 'PREVISÃO ATUALIZADA (a)'
COL_EMPENHADA = 'DESPESAS EMPENHADAS ATÉ O BIMESTRE (f)'
COL_LIQUIDADA = 'DESPESAS LIQUIDADAS ATÉ O BIMESTRE (h)'
COL_DOTACAO_ATUALIZADA = 'DOTAÇÃO ATUALIZADA (e)'

# campo da tela -> (cod_conta, coluna) no RREO Anexo 01
RECEITA_RREO = {
    'total_exceto_intra': ('ReceitasExcetoIntraOrcamentarias',
                           COL_ATE_BIMESTRE),
    'correntes': ('ReceitasCorrentes', COL_ATE_BIMESTRE),
    'tributaria_impostos_taxas': ('ReceitaTributaria', COL_ATE_BIMESTRE),
    'contribuicoes': ('ReceitaDeContribuicoes', COL_ATE_BIMESTRE),
    'patrimonial': ('ReceitaPatrimonial', COL_ATE_BIMESTRE),
    'transferencias_correntes': ('TransferenciasCorrentes',
                                 COL_ATE_BIMESTRE),
    'transferencias_uniao': (
        'TransferenciasCorrentesDaUniaoEDeSuasEntidades',
        COL_ATE_BIMESTRE),
    'transferencias_estados': (
        'TransferenciasCorrentesDosEstadosEDoDistritoFederalEDeSuasEntidades',
        COL_ATE_BIMESTRE),
    'outras_correntes': ('OutrasReceitasCorrentes', COL_ATE_BIMESTRE),
    'capital': ('ReceitasDeCapital', COL_ATE_BIMESTRE),
    'operacoes_credito': ('ReceitasDeOperacoesDeCredito',
                          COL_ATE_BIMESTRE),
    'transferencias_capital': ('TransferenciasDeCapital',
                               COL_ATE_BIMESTRE),
    'previsao_atualizada_total': ('ReceitasExcetoIntraOrcamentarias',
                                  COL_PREVISAO_ATUALIZADA),
    'operacoes_credito_previsao_atualizada': (
        'ReceitasDeOperacoesDeCredito', COL_PREVISAO_ATUALIZADA),
}
DESPESA_RREO = {
    'total_exceto_intra_liquidada': ('DespesasExcetoIntraOrcamentarias',
                                     COL_LIQUIDADA),
    'total_exceto_intra_empenhada': ('DespesasExcetoIntraOrcamentarias',
                                     COL_EMPENHADA),
    'dotacao_atualizada_total': ('TotalDespesas',
                                 COL_DOTACAO_ATUALIZADA),
    'correntes_liquidada': ('DespesasCorrentes', COL_LIQUIDADA),
    'pessoal_encargos_liquidada': ('PessoalEEncargosSociais',
                                   COL_LIQUIDADA),
    'juros_encargos_divida_liquidada': ('JurosEEncargosDaDivida',
                                        COL_LIQUIDADA),
    'outras_correntes_liquidada': ('OutrasDespesasCorrentes',
                                   COL_LIQUIDADA),
    'capital_liquidada': ('DespesasDeCapital', COL_LIQUIDADA),
    'investimentos_liquidada': ('Investimentos', COL_LIQUIDADA),
    'investimentos_empenhada': ('Investimentos', COL_EMPENHADA),
    'investimentos_dotacao_atualizada': ('Investimentos',
                                         COL_DOTACAO_ATUALIZADA),
    'amortizacao_divida_liquidada': ('AmortizacaoDaDivida', COL_LIQUIDADA),
    'superavit_orcamentario': ('Superavit', COL_LIQUIDADA),
}
COLUNAS_FUNCAO_RREO = {
    'dotacao_atualizada': 'DOTAÇÃO ATUALIZADA (a)',
    'empenhada': 'DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)',
    'liquidada': 'DESPESAS LIQUIDADAS ATÉ O BIMESTRE (d)',
    'pct_total_liquidada': '% (d/total d)',
}
# RGF: campo -> (anexo, cod_conta, coluna ou None p/ 'Até o N Quadrimestre')
PESSOAL_RGF = {
    'dtp_12m': ('RGF-Anexo 01', 'DespesaComPessoalTotal', 'Valor'),
    'dtp_pct_rcl_ajustada': ('RGF-Anexo 01', 'DespesaComPessoalTotal',
                             '% sobre a RCL Ajustada'),
    'rcl_ajustada': ('RGF-Anexo 01', 'ReceitaCorrenteLiquidaAjustada',
                     'Valor'),
    'limite_maximo_pct': ('RGF-Anexo 01',
                          'LimiteMaximoDespesaComPessoalTotal',
                          '% sobre a RCL Ajustada'),
    'limite_prudencial_pct': ('RGF-Anexo 01',
                              'LimitePrudencialDespesaComPessoalTotal',
                              '% sobre a RCL Ajustada'),
    'limite_alerta_pct': ('RGF-Anexo 01',
                          'LimiteDeAlertaDespesaComPessoalTotal',
                          '% sobre a RCL Ajustada'),
}
DIVIDA_RGF = {
    'dcl': ('RGF-Anexo 02', 'DividaConsolidadaLiquida', None),
    'dcl_exercicio_anterior': ('RGF-Anexo 02', 'DividaConsolidadaLiquida',
                               'SALDO DO EXERCÍCIO ANTERIOR'),
    'dcl_pct_rcl_ajustada': ('RGF-Anexo 02', 'PercentualDaDCLSobreARCL',
                             None),
    'rcl_ajustada_endividamento': (
        'RGF-Anexo 02',
        'ReceitaCorrenteLiquidaAjustadaParaCalculoDosLimitesDeEndividamento',
        None),
}
# DCA: campo -> (anexo, cod_conta, coluna ou None p/ '31/12/<exercicio>')
DCA_CAMPOS = {
    'receita_total': ('DCA-Anexo I-C', 'TotalReceitas',
                      'Receitas Brutas Realizadas'),
    'receita_corrente': ('DCA-Anexo I-C', 'RO1.0.0.0.00.0.0',
                         'Receitas Brutas Realizadas'),
    'impostos_taxas': ('DCA-Anexo I-C', 'RO1.1.0.0.00.0.0',
                       'Receitas Brutas Realizadas'),
    'iptu': ('DCA-Anexo I-C', 'RO1.1.1.2.50.0.0',
             'Receitas Brutas Realizadas'),
    'iss': ('DCA-Anexo I-C', 'RO1.1.1.4.00.0.0',
            'Receitas Brutas Realizadas'),
    'transferencias_correntes': ('DCA-Anexo I-C', 'RO1.7.0.0.00.0.0',
                                 'Receitas Brutas Realizadas'),
    'fpm': ('DCA-Anexo I-C', 'RO1.7.1.1.51.0.0',
            'Receitas Brutas Realizadas'),
    'icms_cota_parte': ('DCA-Anexo I-C', 'RO1.7.2.1.50.0.0',
                        'Receitas Brutas Realizadas'),
    'ipva_cota_parte': ('DCA-Anexo I-C', 'RO1.7.2.1.51.0.0',
                        'Receitas Brutas Realizadas'),
    'fundeb': ('DCA-Anexo I-C', 'RO1.7.5.0.00.0.0',
               'Receitas Brutas Realizadas'),
    'sus_corrente': ('DCA-Anexo I-C', 'RO1.7.1.3.00.0.0',
                     'Receitas Brutas Realizadas'),
    'receita_capital': ('DCA-Anexo I-C', 'RO2.0.0.0.00.0.0',
                        'Receitas Brutas Realizadas'),
    'despesa_liquidada_total_exceto_intra': (
        'DCA-Anexo I-E', 'TotalDespesas', 'Despesas Liquidadas',
        'Despesas Exceto Intraorçamentárias'),
    'caixa_equivalentes_31dez': ('DCA-Anexo I-AB', 'P1.1.1.0.0.00.00',
                                 None),
    'emprestimos_longo_prazo_31dez': ('DCA-Anexo I-AB',
                                      'P2.2.2.0.0.00.00', None),
}
# Anexos 03/06 do RREO (RCL e resultados): o cod_conta exato só se
# confirma na primeira coleta; até lá o filtro guarda as linhas cuja
# conta nomeia o conceito e o pipeline procura por esses padrões.
_PADROES_ANEXO_03_06 = re.compile(
    r'RECEITA CORRENTE L[IÍ]QUIDA|RESULTADO PRIM[AÁ]RIO|'
    r'RESULTADO NOMINAL', re.I)


def registro_usado(r):
    """True se o registro do Siconfi entra no histórico enxuto.

    Único critério de corte (coletor e enxugamento usam o mesmo):
    contas/colunas mapeadas acima, funções de governo do Anexo 02,
    funções da DCA I-E e linhas de RCL/resultados dos Anexos 03/06."""
    dem, anexo = r.get('demonstrativo'), r.get('anexo')
    cod, coluna, conta = r.get('cod_conta'), r.get('coluna'), r.get('conta')
    if dem == 'RREO' and anexo == 'RREO-Anexo 01':
        return (cod, coluna) in (set(RECEITA_RREO.values())
                                 | set(DESPESA_RREO.values()))
    if dem == 'RREO' and anexo == 'RREO-Anexo 02':
        return (cod == 'RREO2TotalDespesas' and conta in FUNCOES
                and coluna in COLUNAS_FUNCAO_RREO.values())
    if dem == 'RREO' and anexo in ('RREO-Anexo 03', 'RREO-Anexo 06'):
        return bool(conta and _PADROES_ANEXO_03_06.search(conta))
    if dem == 'RGF':
        for mapa in (PESSOAL_RGF, DIVIDA_RGF):
            for anx, c, col in mapa.values():
                if anexo == anx and cod == c and (
                        col is None and (coluna or '').startswith('Até o')
                        or coluna == col):
                    return True
        return False
    if dem == 'DCA':
        if anexo == 'DCA-Anexo I-E' and cod == 'TotalDespesas' \
                and coluna == 'Despesas Liquidadas' \
                and conta and re.match(r'^\d{2} - ', conta):
            return True
        return any(anexo == anx and cod == c
                   and (len(campo) < 4 or conta == campo[3])
                   and (campo[2] is None
                        and (coluna or '').startswith('31/12/')
                        or coluna == campo[2])
                   for campo in DCA_CAMPOS.values()
                   for anx, c in [(campo[0], campo[1])])
    return False


def _indice(registros):
    """{(dem, exercicio, periodo, anexo, cod, conta, coluna): valor}"""
    return {(r['demonstrativo'], r['exercicio'], r['periodo'], r['anexo'],
             r['cod_conta'], r['conta'], r['coluna']): r['valor']
            for r in registros}


def _valor(idx, dem, exercicio, periodo, anexo, cod, coluna, conta=None):
    if conta is not None:
        return idx.get((dem, exercicio, periodo, anexo, cod, conta, coluna))
    for (d, e, p, a, c, _conta, col), valor in idx.items():
        if (d, e, p, a, c, col) == (dem, exercicio, periodo, anexo, cod,
                                    coluna):
            return valor
    return None


def _periodos(registros, dem):
    return sorted({(r['exercicio'], r['periodo']) for r in registros
                   if r['demonstrativo'] == dem and r['periodo'] is not None})


def _bloco_rreo(idx, registros, exercicio, periodo, lacunas, rotulo_curto):
    receita, despesa = {}, {}
    _cod_prev, _col_prev = RECEITA_RREO[
        'operacoes_credito_previsao_atualizada']
    receita['operacoes_credito_previsao_atualizada'] = _valor(
        idx, 'RREO', exercicio, periodo, 'RREO-Anexo 01',
        _cod_prev, _col_prev)
    for campo, (cod, coluna) in RECEITA_RREO.items():
        valor = _valor(idx, 'RREO', exercicio, periodo, 'RREO-Anexo 01',
                       cod, coluna)
        if valor is None and campo == 'operacoes_credito':
            # Sem linha de realizado e com previsão/saldo iguais, o
            # realizado é zero declarado pela ausência + nota (captura
            # 28/12/2026); sem previsão também, é lacuna, não zero.
            previsao = receita.get('operacoes_credito_previsao_atualizada')
            receita[campo] = 0 if previsao is not None else None
            if previsao is not None:
                valor_br = (f'{previsao:,.2f}'.replace(',', 'X')
                            .replace('.', ',').replace('X', '.'))
                receita['nota_operacoes_credito'] = (
                    f'Previsão de R$ {valor_br} em operações de '
                    f'crédito e nada realizado até '
                    f'{MESES_BIMESTRE[periodo].split("–")[1]}/{exercicio} '
                    f'(sem linha de realizado no RREO).')
        else:
            receita[campo] = valor
        if receita[campo] is None:
            lacunas.append(f'RREO {exercicio}/{periodo}º bimestre: '
                           f'{campo} sem registro no histórico Siconfi')
    # previsão de operações de crédito é detalhe da nota, não campo solto
    receita.pop('operacoes_credito_previsao_atualizada', None)
    for campo, (cod, coluna) in DESPESA_RREO.items():
        despesa[campo] = _valor(idx, 'RREO', exercicio, periodo,
                                'RREO-Anexo 01', cod, coluna)
        if despesa[campo] is None:
            lacunas.append(f'RREO {exercicio}/{periodo}º bimestre: '
                           f'{campo} sem registro no histórico Siconfi')
    funcoes = []
    for funcao in FUNCOES:
        linha = {'funcao': funcao}
        for campo, coluna in COLUNAS_FUNCAO_RREO.items():
            linha[campo] = _valor(idx, 'RREO', exercicio, periodo,
                                  'RREO-Anexo 02', 'RREO2TotalDespesas',
                                  coluna, conta=funcao)
        if linha['liquidada'] is None \
                and linha['dotacao_atualizada'] is not None \
                and linha['empenhada'] is None:
            # Anexo 02 omite linha zerada: dotação presente sem
            # empenhada/liquidada é zero com ressalva declarada
            # (Saneamento 2026 na captura de 28/12/2026).
            linha['empenhada'] = 0
            linha['liquidada'] = 0
            linha['pct_total_liquidada'] = 0
            linha['ressalva'] = (
                'Dotação presente e nenhuma despesa empenhada/'
                'liquidada registrada até o bimestre no RREO Anexo 02 '
                '(linha zerada omitida pela fonte).')
        if linha['liquidada'] is not None:
            funcoes.append(linha)
    funcoes.sort(key=lambda l: -l['liquidada'])
    # RCL e resultados: Anexo 03/06 quando coletados; senão lacuna
    # declarada (rcl_12m derivada rotulada, ver docstring do módulo).
    rcl = {'rcl_12m': None, 'rcl_ajustada_endividamento_12m': None,
           'rcl_ajustada_pessoal_12m': None, 'resultado_primario': None,
           'resultado_nominal': None}
    for r in registros:
        if r['demonstrativo'] != 'RREO' or r['exercicio'] != exercicio \
                or r['periodo'] != periodo \
                or r['anexo'] not in ('RREO-Anexo 03', 'RREO-Anexo 06'):
            continue
        conta = (r['conta'] or '').upper()
        if 'AJUSTADA' in conta and 'ENDIVIDAMENTO' in conta:
            rcl['rcl_ajustada_endividamento_12m'] = r['valor']
        elif 'AJUSTADA' in conta and 'PESSOAL' in conta:
            rcl['rcl_ajustada_pessoal_12m'] = r['valor']
        elif 'RECEITA CORRENTE' in conta and 'AJUSTADA' not in conta:
            rcl['rcl_12m'] = r['valor']
        elif 'RESULTADO PRIM' in conta:
            rcl['resultado_primario'] = r['valor']
        elif 'RESULTADO NOMINAL' in conta:
            rcl['resultado_nominal'] = r['valor']
    if rcl['rcl_12m'] is None and periodo == 6 \
            and receita.get('correntes') is not None:
        rcl['rcl_12m'] = receita['correntes']
        rcl['rcl_12m_origem'] = (
            'derivada da receita corrente do ano fechado (RREO Anexo '
            '01); Anexo 03 ainda não coletado')
    if rcl['rcl_12m'] is None:
        correntes = receita.get('correntes')
        anterior_total = _valor(idx, 'RREO', exercicio - 1, 6,
                                'RREO-Anexo 01', 'ReceitasCorrentes',
                                COL_ATE_BIMESTRE)
        anterior_ate = _valor(idx, 'RREO', exercicio - 1, periodo,
                              'RREO-Anexo 01', 'ReceitasCorrentes',
                              COL_ATE_BIMESTRE)
        if None not in (correntes, anterior_total, anterior_ate):
            rcl['rcl_12m'] = round(
                correntes + (anterior_total - anterior_ate), 2)
            rcl['rcl_12m_origem'] = (
                'derivada da receita corrente de 12 meses (RREO Anexo '
                '01: correntes até o bimestre + trecho final do '
                'exercício anterior); Anexo 03 ainda não coletado')
    for campo, valor in rcl.items():
        if valor is None and not campo.endswith('_origem'):
            lacunas.append(
                f'RREO {exercicio}/{periodo}º bimestre: {campo} vive '
                f'nos Anexos 03/06, ainda sem coleta no histórico '
                f'Siconfi (coletor mensal passou a consultá-los na '
                f'v1.6); null declarado, não copiado da foto antiga')
    parcial = periodo < 6
    return {
        'exercicio': exercicio, 'periodo': periodo,
        'rotulo': (f'{periodo}º bimestre de {exercicio} '
                   f'({MESES_BIMESTRE[periodo]}'
                   + (f', parcial jan–{MESES_BIMESTRE[periodo].split("–")[1]}'
                      if parcial else ', ano fechado') + ')'),
        'periodo_descricao': rotulo_curto,
        'parcial': parcial,
        'receita_realizada_ate_o_bimestre': receita,
        'despesa_por_natureza': despesa,
        'despesa_por_funcao': funcoes,
        'rcl_e_resultados': rcl,
    }


def _bloco_rgf(idx, exercicio, periodo, lacunas):
    def montar(mapa):
        bloco = {}
        for campo, (anexo, cod, coluna) in mapa.items():
            col = coluna or f'Até o {periodo}º Quadrimestre'
            bloco[campo] = _valor(idx, 'RGF', exercicio, periodo, anexo,
                                  cod, col)
            if bloco[campo] is None:
                lacunas.append(f'RGF {exercicio}/{periodo}º quadrimestre: '
                               f'{campo} sem registro no histórico')
        return bloco
    divida = montar(DIVIDA_RGF)
    # Limite de 120% da RCL ajustada: Resolução do Senado Federal
    # nº 40/2001 (municípios) — constante legal, não dado coletado.
    divida['limite_senado_pct'] = 120
    divida['limite_senado_fonte'] = ('Resolução do Senado Federal '
                                     'nº 40/2001 (limite da DCL municipal)')
    return {
        'exercicio': exercicio, 'periodo': periodo,
        'rotulo': (f'{periodo}º quadrimestre de {exercicio} '
                   f'({MESES_QUADRIMESTRE[periodo]}, Poder Executivo; '
                   f'pessoal e dívida dos últimos 12 meses)'),
        'pessoal_lrf': montar(PESSOAL_RGF),
        'divida_lrf': divida,
    }


def _bloco_dca(idx, registros, exercicio, lacunas):
    bloco = {'exercicio': exercicio,
             'rotulo': f'DCA exercício {exercicio} (ano fechado)'}
    for campo, definicao in DCA_CAMPOS.items():
        anexo, cod, coluna = definicao[:3]
        conta = definicao[3] if len(definicao) > 3 else None
        col = coluna or f'31/12/{exercicio}'
        bloco[campo] = _valor(idx, 'DCA', exercicio, None, anexo, cod,
                              col, conta=conta)
        if bloco[campo] is None:
            lacunas.append(f'DCA {exercicio}: {campo} sem registro no '
                           f'histórico Siconfi')
    funcoes = []
    for r in registros:
        if r['demonstrativo'] == 'DCA' and r['exercicio'] == exercicio \
                and r['anexo'] == 'DCA-Anexo I-E' \
                and r['cod_conta'] == 'TotalDespesas' \
                and r['coluna'] == 'Despesas Liquidadas' \
                and r['conta'] and re.match(r'^\d{2} - ', r['conta']):
            codigo, nome = r['conta'].split(' - ', 1)
            funcoes.append({'funcao': nome, 'codigo': codigo,
                            'liquidada': r['valor']})
    funcoes.sort(key=lambda l: -l['liquidada'])
    bloco['despesa_por_funcao_liquidada'] = funcoes
    return bloco


def _bloco_bcb(hist_bcb, ano_corrente, lacunas):
    series = (hist_bcb or {}).get('series') or {}
    ipca = series.get('ipca', {}).get('dados') or []
    selic = series.get('selic_meta', {}).get('dados') or []
    if not ipca or not selic:
        lacunas.append('BCB: histórico bcb.json ausente ou vazio; '
                       'IPCA/Selic null declarados')
        return None
    # Janela de exibição: 6 anos civis incluindo o corrente
    # (2021–2026 na v1.6); o histórico completo fica em bcb.json.
    inicio_janela = f'{ano_corrente - 5}-01-01'
    ipca_janela = [[d, v] for d, v in ipca if d >= inicio_janela]
    acumulado = (hist_bcb.get('ipca_acumulado_12m') or {}).get('dados') or []
    if not acumulado:  # deriva dos 12 meses, como o coletor BCB
        for i in range(11, len(ipca)):
            fator = 1.0
            for _d, v in ipca[i - 11:i + 1]:
                fator *= 1 + v / 100
            acumulado.append([ipca[i][0], round((fator - 1) * 100, 2)])
    acumulado_janela = [[d, v] for d, v in acumulado
                        if d >= inicio_janela][-60:]
    fim_de_mes, mudancas = [], []
    anterior = None
    por_mes = {}
    for dia, valor in selic:
        if dia >= inicio_janela:
            por_mes[dia[:7]] = [dia, valor]
        if anterior is not None and valor != anterior \
                and dia >= inicio_janela:
            mudancas.append({'data': dia, 'de_pct_aa': anterior,
                             'para_pct_aa': valor})
        anterior = valor
    for mes in sorted(por_mes):
        dia, valor = por_mes[mes]
        fim_de_mes.append({'mes': mes, 'data': dia, 'meta_pct_aa': valor})
    return {
        'ipca_12m': {
            'ultimo_mes': acumulado[-1][0][:7],
            'acumulado_12m_pct': acumulado[-1][1],
            'serie_12m': [{'mes': d[:7], 'acumulado_12m_pct': v}
                          for d, v in acumulado_janela],
            'nota': ('Calculado das variações mensais da série 433 do '
                     'BCB; último mês fechado do IPCA no histórico é '
                     f"{acumulado[-1][0][:7]}.")},
        'selic': {
            'meta_atual_pct_aa': selic[-1][1], 'data': selic[-1][0],
            'serie_fim_de_mes': fim_de_mes,
            'mudancas_de_patamar': mudancas,
            'nota': ('Meta Selic (série 432, % ao ano), diária na fonte '
                     'e resumida aqui ao fim de cada mês, com a lista '
                     f'de mudanças de patamar desde '
                     f'{inicio_janela[:4]}.')},
        'serie': {'ipca_mensal_pct': [
            {'mes': d[:7], 'variacao_pct': v} for d, v in ipca_janela]},
    }


def gerar_financas(hist_siconfi, hist_bcb, referencias, versao, gerado_em):
    """Dict completo do financas.json, ou None sem base Siconfi.

    referencias: historico/referencias.json já carregado (bloco
    ibge_financas); ausente vira lacuna, não derruba o resto."""
    registros = (hist_siconfi or {}).get('registros') or []
    if not registros:
        print('[financas] histórico Siconfi ausente/vazio: financas.json '
              'não regenerado (arquivo existente mantido)')
        return None
    idx = _indice(registros)
    lacunas = []
    periodos_rreo = _periodos(registros, 'RREO')
    periodos_rgf = _periodos(registros, 'RGF')
    exercicios_dca = sorted({r['exercicio'] for r in registros
                             if r['demonstrativo'] == 'DCA'})
    if not periodos_rreo or not periodos_rgf:
        print('[financas] Siconfi sem RREO/RGF no histórico: financas.json '
              'não regenerado (arquivo existente mantido)')
        return None
    ex_rreo, per_rreo = periodos_rreo[-1]
    rreo = _bloco_rreo(idx, registros, ex_rreo, per_rreo, lacunas,
                       f'RREO {ex_rreo} até o {per_rreo}º bimestre')
    # Exercício anterior fechado (6º bimestre), para comparação
    rreo_anterior = None
    if (ex_rreo - 1, 6) in periodos_rreo:
        rreo_anterior = _bloco_rreo(
            idx, registros, ex_rreo - 1, 6, lacunas,
            f'RREO {ex_rreo - 1} ano fechado (6º bimestre)')
    else:
        lacunas.append(f'RREO {ex_rreo - 1} fechado (6º bimestre) sem '
                       f'registro no histórico; comparação ausente')
    ex_rgf, per_rgf = periodos_rgf[-1]
    rgf = _bloco_rgf(idx, ex_rgf, per_rgf, lacunas)
    dca = (_bloco_dca(idx, registros, exercicios_dca[-1], lacunas)
           if exercicios_dca else None)
    if dca is None:
        lacunas.append('DCA sem registro no histórico Siconfi')
    bcb = _bloco_bcb(hist_bcb, ex_rreo, lacunas)
    ibge = (referencias or {}).get('ibge_financas')
    if not ibge:
        lacunas.append('IBGE: bloco ibge_financas ausente em '
                       'historico/referencias.json; população/PIB null')
        ibge = None
    periodo_txt = (
        f"Siconfi: {rreo['rotulo']}"
        + (f" e {rreo_anterior['rotulo']}" if rreo_anterior else '')
        + f"; {rgf['rotulo']}"
        + (f"; {dca['rotulo']}" if dca else '')
        + (f"; BCB: IPCA até {bcb['ipca_12m']['ultimo_mes']}, Selic "
           f"até {bcb['selic']['data']}" if bcb else '')
        + ('; IBGE: população estimada e PIB municipal da captura '
           'datada em referencias.json' if ibge else ''))
    return {
        'meta': {
            'versao': versao,
            'versao_ferramenta': versao,
            'gerado_em': gerado_em,
            'fontes': [
                'Tesouro Nacional/Siconfi (RREO, RGF e DCA de '
                'Guaratinguetá, id_ente 3518404) — '
                'data/historico/siconfi.json',
                'Banco Central do Brasil/SGS (IPCA série 433, Selic '
                'meta série 432) — data/historico/bcb.json',
                'IBGE/SIDRA (tabela 6579 população estimada; tabela '
                '5938 PIB municipal) — bloco ibge_financas de '
                'data/historico/referencias.json',
            ],
            'fonte': ('Tesouro Nacional/Siconfi; Banco Central do '
                      'Brasil (SGS); IBGE/SIDRA'),
            'periodo': periodo_txt,
            'cobertura': ('Guaratinguetá (SP), IBGE 3518404, nas fontes '
                          'municipais; IPCA e Selic são nacionais '
                          '(deflator/contexto, não dado do município)'),
            'unidade': ('valores monetários em reais correntes (R$), '
                        'sem correção pela inflação, salvo onde '
                        'indicado; PIB e valor adicionado em mil reais '
                        'correntes'),
            'limitacoes': (
                'Valores declarados pela Prefeitura ao Siconfi (não '
                'auditados aqui); RREO do exercício corrente é parcial '
                'até o bimestre indicado e não se compara direto com '
                'ano fechado. “Despesa por função” classifica por área '
                '(Saúde, Educação, Urbanismo…): Urbanismo mistura '
                'infraestrutura urbana e serviços urbanos e não é '
                'sinônimo de “obras”; o recorte mais próximo de obra '
                'nova é Investimentos (natureza da despesa), que '
                'também inclui equipamentos. Pessoal (DTP) e dívida '
                '(DCL) são dos últimos 12 meses até o quadrimestre do '
                'RGF, com limites da LRF. População estimada não tem '
                '2022/2023 na série do IBGE (anos do Censo e da revisão '
                'pós-censo); PIB municipal e valor adicionado têm os '
                'anos vazios da fonte como ausência, nunca zero. IPCA '
                'acumulado de 12 meses é calculado a partir das '
                'variações mensais do BCB.'),
            'lacunas': lacunas,
            'geracao': ('Gerado por scripts/gerar_snapshots.py '
                        '(scripts/coletores/financas.py) a partir dos '
                        'históricos; coletor mensal (Siconfi) e diário '
                        '(BCB) regeneram ao fim de cada coleta.'),
        },
        'siconfi': {
            'ente': 'Prefeitura Municipal de Guaratinguetá - SP',
            'id_ente': 3518404,
            'nota_obras': ('Para “quanto foi para obras”, ler juntos: '
                           'função Urbanismo (infraestrutura + serviços '
                           'urbanos), função Transporte e Investimentos '
                           'liquidado/empenhado (natureza da despesa). '
                           'Nenhum dos três, sozinho, é “gasto em '
                           'obras”.'),
        },
        'rreo': rreo,
        'rreo_exercicio_anterior': rreo_anterior,
        'rgf': rgf,
        'dca': dca,
        'bcb': bcb,
        'ibge': ibge,
    }
