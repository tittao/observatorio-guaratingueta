#!/usr/bin/env python3
"""Gera data/indice-dados.json: catálogo dos arquivos baixáveis da base.

Finalidade: alimentar a página "Baixar dados brutos" com nome, tamanho,
formato, data de modificação, licença e descrição POR ARQUIVO de cada
arquivo em data/, mais manual-ia.md e llms.txt da raiz.
Entradas: a árvore data/ do repositório (+ manual-ia.md, llms.txt).
Saídas: data/indice-dados.json (incluído na própria lista; tamanho e
data dele referem-se à geração anterior, pois ele se descreve).

Rodado pelos coletores ao fim de cada coleta e à mão quando um arquivo
novo entra na base: python3 scripts/gerar_indice_dados.py
Arquivo novo sem descrição no mapa usa a descrição da pasta — ao criar
arquivo novo, adicione a descrição dele em DESCRICOES_ARQUIVO.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'scripts', 'coletores'))
from comum import VERSAO  # noqa: E402

DATA = os.path.join(RAIZ, 'data')
BRT = timezone(timedelta(hours=-3))

# Descrição leiga por pasta (fallback); arquivo com descrição própria
# usa a sua — descrição genérica repetida não ajuda quem baixa.
DESCRICOES_PASTA = {
    '': 'Snapshot pronto para leitura (o que as telas mostram).',
    'historico': 'Histórico canônico: série completa guardada, base dos snapshots.',
    'geografia': 'Camada de mapa (GeoJSON), simplificada para a web.',
    'meteorologia': 'Previsão e avisos recentes guardados pelo coletor.',
    'documentos': 'Documento para leitura por pessoas e por IAs.',
}
DESCRICOES_ARQUIVO = {
    'data/chuva.json': 'Chuva diária ANA 58204000 desde 2018: totais, normais, extremos, dias parciais marcados.',
    'data/cemaden.json': 'Pluviômetros CEMADEN por bairro: série diária e acumulados correntes 1–96 h.',
    'data/rios.json': 'Paraíba, Piagui, Mottas e Rio Comprido: nível, vazão, percentis e qualidade da série.',
    'data/reservatorios.json': 'Reservatórios ONS da bacia (Paraibuna, Santa Branca, Jaguari, Funil) e correlação de defasagem.',
    'data/alertas.json': 'Avisos INMET (vigentes, futuros e histórico), SMS Defesa Civil, CEMADEN e Atlas de Desastres.',
    'data/clima.json': 'ERA5 (modelo), ONI/El Niño, qualidade do ar CETESB, focos INPE e previsões guardadas.',
    'data/territorio.json': 'MapBiomas 1985–2025, contexto municipal IBGE, IPVS 2022 e FBDS.',
    'data/indicadores.json': 'Indicadores municipais: educação, saúde, assistência, segurança, infraestrutura e estudos.',
    'data/fontes.json': 'Fontes capturadas (retratos datados): UCs, qualidade da água, SAEG, risco IG, restauração.',
    'data/fontes-registro.json': 'Registro das fontes com data da última atualização de cada uma.',
    'data/planos.json': 'Planos municipais (PMMA, macrodrenagem, abastecimento, PLANCON) com documento e página.',
    'data/mottas.json': 'Barragem dos Mottas: Plano de Segurança da Barragem, estrutura, inspeção e ruptura.',
    'data/geografia/bombas-drenagem.geojson': 'Pontos de bombeamento de drenagem (coordenadas do autor, 28/12/2026).',
    'data/geografia/mottas-mancha-c1.geojson': 'Mancha hipotética de profundidade dos Mottas, cenário C1 do PAE 2022 (planejamento, não previsão).',
    'data/geografia/plano-diretor-zonas.geojson': 'Plano Diretor Anexos I/VI: macrozonas e zonas geográficas vetorizadas das pranchas.',
    'data/piagui.json': 'Barragem Piagui, pôlder irrigado e produção municipal de arroz (PAM/IBGE, CATI).',
    'data/jardim-rony.json': 'Pôlder urbano do Jardim Rony: decreto de 1973, convênio DAEE, bombas e indicadores.',
    'data/barragens.json': 'Inventário SNISB/ANA das barragens de Guaratinguetá (sem nome de pessoa física).',
    'data/censo-setores.json': 'Censo 2022 por setor censitário processado: cor ou raça, renda do responsável, água, esgoto e alfabetização por setor, cruzamentos com risco IG, mancha dos Mottas, altitude e distância ao rio, e o resultado completo do teste de racismo ambiental da v1.15.1.',
    'data/canonico.json': 'Registro canônico de valores da plataforma (v1.16): cada valor oficial com id, fonte, recorte, período e regra de precedência. População residente e composição por cor ou raça são as do Censo 2022; estimativa do IBGE entra rotulada como estimativa. Gerado por scripts/gerar_canonico.py.',
    'data/motor-indicadores.json': 'Motor de indicadores (v1.16): indicadores síntese de todos os temas, calculados a partir das bases e do registro canônico, consumidos por Dashboard, Indicadores, Relatórios e pelo Worker da IA. Gerado por scripts/gerar_canonico.py.',
    'data/frescor.json': 'Frescor por fonte (v1.16): última coleta bem sucedida, cadência declarada e estado de cada coletor, gerado de data/status.json. Desde a v1.21.1 a geração é dos coletores, a cada rodada, pelo scripts/gerar_frescor.py, e o arquivo fica fora do zip de publicação. Fonte atrasada aparece como atrasada.',
    'data/matriz-cruzamentos.json': 'Matriz pública de cruzamentos entre bases (v1.16): cada cruzamento classificado como calculado e exibido, calculado sem exibição por decisão registrada, ou impossível hoje com lacuna e rota.',
    'data/risco-hidro-social.json': 'Risco hidro social por setor (v1.21): índice composto por setor censitário combinando ameaça (risco IG de inundação e escorregamento e mancha C1 dos Mottas), exposição (pessoas estimadas na área ameaçada, interpolação areal) e vulnerabilidade (renda mediana do responsável, domicílios sem esgoto em rede e analfabetismo, Censo 2022), com pesos pelo método CRITIC calculados dos próprios setores e publicados no arquivo. Gerado por scripts/cruzamentos_v121.py.',
    'data/restauracao-prioridade.json': 'Prioridade de restauração de APP (v1.21): síntese municipal do déficit de APP (ACEVP, Mapas do Vale 2026) cruzada com potencial de restauração, bacias prioritárias e recorrência de alagamento por bacia nomeada do Plano de Macrodrenagem, com a declaração do cruzamento espacial fino impossível nesta versão e a rota de fechamento. Gerado por scripts/cruzamentos_v121.py.',
    'data/catalogo-dcat.jsonld': 'Catálogo de conjuntos de dados em perfil DCAT-BR simplificado (JSON-LD), gerado do índice de dados por scripts/gerar_canonico.py.',
    'data/saude-series.json': 'Séries reais de saúde extraídas do DATASUS (SIM, SINASC, SIH, vacinação, CNES) para Guaratinguetá, com comparação e limitação por bloco.',
    'data/educacao-series.json': 'Séries reais de educação extraídas do INEP (Censo Escolar por escola e IDEB) para Guaratinguetá, com comparação e limitação por bloco.',
    'data/geografia/setores-2022.geojson': 'Malha definitiva dos 251 setores censitários de 2022 com atributos por setor: bairro do IBGE, população, participação negra e branca, renda mediana do responsável, frações de risco e de mancha, distância ao rio e altitude.',
    'data/racismo.json': 'Racismo estrutural: censos 1872/2010/2022 com categoria de época, mecanismos documentados, linha do tempo, estudos locais e desenho do teste de racismo ambiental com veredito.',
    'data/fontes-novas.json': 'Fontes novas da v1.15: Hub SP Águas, ANA SAR, SIGA CEIVAP, SNISB, ANEEL SIGA, SGB/IPT, AdaptaBrasil, Sisagua, CEMADEN além do pluviômetro, API HidroWeb, ONS aberto, S2iD e CETESB, com estado de integração, licença, limitação e a divergência SINISA resolvida.',
    'data/saude.json': 'Saúde: rede municipal, CNES, DATASUS (SIM, SINASC, SINAN, SIH, SIA, vacinação) e COVID com recortes datados, indicadores e lacunas.',
    'data/geografia/escolas-municipais.geojson': 'Escolas municipais de Guaratinguetá com coordenada por geocodificação declarada do endereço oficial (Prefeitura), para o mapa dentro da página Educação. Precisão e método por ponto no meta do arquivo.',
    'data/geografia/equipamentos-saude.geojson': 'Unidades municipais de saúde (CNES e Prefeitura) com coordenada por geocodificação declarada do endereço oficial, para o mapa dentro da página Saúde. Precisão e método por ponto no meta do arquivo.',
    'data/usina-sodre.json': 'CGH Sodré: cadastro atual da ANEEL SIGA (operação desde 2013, 1.012 kW, titular SZO), barragem no SNISB, história do acervo Memória da Eletricidade e divergências declaradas entre as fontes.',
    'data/educacao.json': 'Educação: escolas municipais, Censo Escolar 2026 para FUNDEB, IDEB confirmado até 2023, indicadores e lacunas.',
    'data/saneamento.json': 'SINISA: água, esgoto, coleta, tratamento, perdas e resíduos, com divergências SAEG.',
    'data/plano-diretor.json': 'Plano Diretor LC 56/2022: macrozonas, zonas, diretrizes e prazos do art. 289.',
    'data/mobilidade.json': 'Frota SENATRAN e preços/vendas de combustível ANP, com cruzamentos.',
    'data/internet.json': 'Cobertura de internet e telefonia móvel ANATEL por tecnologia.',
    'data/estudos-cruzamentos.json': 'Cruzamento dos 47 estudos acadêmicos com dado atual: número do estudo × ferramenta hoje, leitura, decisão e links.',
    'data/areia.json': 'Extração de areia Roseira–Guaratinguetá: cavas, licenciamento CETESB/ANM e efeitos na calha.',
    'data/nascentes.json': 'Parque das Nascentes como fonte técnica: registro 2015, área, atores, alegação separada e lacunas (sem catalogação pública).',
    'data/historia-vale.json': 'História do SVP/DAEE, pôlderes e retificação do Paraíba, linha do tempo 1892–2026.',
    'data/inpe.json': 'INPE: PRODES/DETER, BDQueimadas, SISAM, Brazil Data Cube e CPTEC sazonal.',
    'data/financas.json': 'Finanças e índices gerados do histórico: Siconfi (receita, despesa, pessoal, dívida), BCB IPCA/Selic e IBGE população/PIB.',
    'data/validacao.json': 'Validação metodológica: QC pluviométrico, hindcast do semáforo (POD/FAR/CSI), ERA5/Open-Meteo × ANA e correlação montante pré-branqueada.',
    'data/catalogo.json': 'Inventário das séries do histórico canônico e contagem de registros.',
    'data/status.json': 'Estado dos coletores: última coleta OK/erro por fonte e log das rodadas.',
    'data/indice-dados.json': 'Este índice (tamanho/data são os da geração anterior).',
    'data/historico/README.md': 'Como o histórico canônico é organizado e mantido pelos coletores.',
    'data/historico/chuva-ana.json': 'Histórico canônico da chuva diária ANA 58204000, com leituras por dia.',
    'data/historico/rios-ana.json': 'Histórico canônico de nível/vazão do Paraíba e do Piagui (ANA).',
    'data/historico/sibh.json': 'Histórico canônico SIBH/SP Águas: Mottas, Rio Comprido e pluviômetro (valor bruto).',
    'data/historico/reservatorios-ons.json': 'Histórico canônico diário dos 4 reservatórios ONS.',
    'data/historico/cemaden.json': 'Histórico canônico CEMADEN: diário por estação, acumulados correntes e alertas.',
    'data/historico/inmet-avisos.json': 'Histórico canônico dos avisos INMET que abrangem Guaratinguetá.',
    'data/historico/previsoes.json': 'Previsões guardadas (CPTEC, INMET, Open-Meteo) para conferência previsão × medido.',
    'data/historico/era5.json': 'Histórico canônico ERA5 diário (reanálise/modelo, rotulado).',
    'data/historico/oni.json': 'Índice ONI (El Niño/La Niña) da NOAA/CPC desde 1950.',
    'data/historico/cetesb-ar.json': 'Boletins de qualidade do ar CETESB guardados.',
    'data/historico/inpe-focos.json': 'Focos de calor INPE/BDQueimadas no município.',
    'data/historico/saeg-qualidade.json': 'Qualidade da água distribuída SAEG, mês a mês por sistema.',
    'data/historico/referencias.json': 'Referências capturadas: Defesa Civil SMS, Atlas, MapBiomas, IPVS, FBDS e IBGE população/PIB.',
    'data/historico/bcb.json': 'BCB/SGS: IPCA mensal (deflator) e meta Selic, com IPCA acumulado em 12 meses.',
    'data/historico/siconfi.json': 'Siconfi/Tesouro enxuto: só as contas do pipeline de finanças (RREO, RGF, DCA; id_ente 3518404).',
    'data/meteorologia/avisos-inmet.json': 'Avisos INMET vigentes e futuros conhecidos (o navegador filtra por data).',
    'data/meteorologia/guaratingueta-hoje.json': 'Previsão Open-Meteo mais recente (modelo, CC BY 4.0).',
    'data/meteorologia/historico-recente.json': 'Dias recentes da previsão Open-Meteo (chuva e temperatura).',
    'data/meteorologia/status-atualizacao.json': 'Carimbo da última atualização meteorológica.',
    'data/geografia/catalogo-camadas.json': 'Catálogo das camadas de mapa com fonte e ano de cada uma.',
    'data/geografia/limite.geojson': 'Limite municipal de Guaratinguetá.',
    'data/geografia/setores.geojson': 'Setores censitários 2022 com população e vulnerabilidade.',
    'data/geografia/rios-simples.geojson': 'Cursos d’água simplificados para a web.',
    'data/geografia/rios-duplos.geojson': 'Cursos d’água em margem dupla (rios largos).',
    'data/geografia/nascentes.geojson': 'Nascentes mapeadas (FBDS).',
    'data/geografia/app.geojson': 'Áreas de Preservação Permanente (FBDS).',
    'data/geografia/ottobacias-nivel5.geojson': 'Ottobacias nível 5 (ANA).',
    'data/geografia/ottobacias-nivel6.geojson': 'Ottobacias nível 6 (ANA).',
    'data/geografia/estacoes-snirh.geojson': 'Estações de monitoramento SNIRH/ANA no entorno.',
    'data/geografia/pontos-cetesb.geojson': 'Pontos de monitoramento CETESB (água e ar).',
    'data/geografia/unidades-conservacao.geojson': 'Unidades de Conservação e APAs que abrangem o município.',
    'data/geografia/fcu-eufrasio-fernandes.geojson': 'Favela/comunidade urbana Eufrásio Fernandes (IBGE FCU).',
    'data/geografia/remanescentes-inventario-2020.geojson': 'Remanescentes de vegetação do Inventário Florestal 2020.',
    'data/geografia/potencial-restauracao-acevp.geojson': 'Áreas com potencial de restauração (ACEVP).',
    'data/geografia/restauracao-prioritaria-sma2018.geojson': 'Áreas prioritárias de restauração (SMA 2018).',
    'data/geografia/risco-ig-inundacao.geojson': 'Áreas de risco de inundação (Instituto Geológico).',
    'data/geografia/risco-ig-escorregamento.geojson': 'Áreas de risco de escorregamento (Instituto Geológico).',
    'data/geografia/suscetibilidade-inundacao.geojson': 'Suscetibilidade a inundação (IPT/CPRM 2015).',
    'data/geografia/suscetibilidade-enxurradas.geojson': 'Suscetibilidade a enxurradas (IPT/CPRM 2015).',
    'data/geografia/suscetibilidade-movimento.geojson': 'Suscetibilidade a movimento de massa (IPT/CPRM 2015).',
    'manual-ia.md': 'Manual único para IAs: como consultar os dados e citar as fontes.',
    'llms.txt': 'Índice curto para IAs (llms.txt): portas de entrada e arquivos principais.',
}
LICENCA = ('Ferramenta sob licença MIT; dados das fontes públicas citadas '
           'em Metodologia e Fontes — cite a fonte original ao reutilizar.')


def _entrada(caminho, grupo):
    relativo = os.path.relpath(caminho, RAIZ).replace(os.sep, '/')
    stat = os.stat(caminho)
    return {
        'caminho': relativo,
        'grupo': grupo,
        'descricao': DESCRICOES_ARQUIVO.get(
            relativo, DESCRICOES_PASTA.get(grupo, DESCRICOES_PASTA[''])),
        'formato': os.path.splitext(caminho)[1].lstrip('.').upper() or '—',
        'bytes': stat.st_size,
        'modificado_em': datetime.fromtimestamp(
            stat.st_mtime, BRT).isoformat(timespec='seconds'),
        'licenca': LICENCA,
    }


def main():
    arquivos = []
    for pasta, _subpastas, nomes in os.walk(DATA):
        for nome in sorted(nomes):
            if nome.endswith('.tmp'):
                continue
            subpasta = os.path.relpath(pasta, DATA).replace(os.sep, '/')
            if subpasta == '.':
                subpasta = ''
            arquivos.append(_entrada(os.path.join(pasta, nome),
                                     subpasta or 'snapshots'))
    # documentos da raiz que a página de dados deve oferecer também
    for nome in ('manual-ia.md', 'llms.txt'):
        caminho = os.path.join(RAIZ, nome)
        if os.path.exists(caminho):
            arquivos.append(_entrada(caminho, 'documentos'))
    arquivos.sort(key=lambda a: (a['grupo'], a['caminho']))
    indice = {
        'gerado_em': datetime.now(BRT).isoformat(timespec='seconds'),
        'versao_ferramenta': VERSAO,
        'total_arquivos': len(arquivos),
        'total_bytes': sum(a['bytes'] for a in arquivos),
        'arquivos': arquivos,
    }
    destino = os.path.join(DATA, 'indice-dados.json')
    with open(destino + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(indice, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(destino + '.tmp', destino)
    sem_descricao = [a['caminho'] for a in arquivos
                     if a['caminho'] not in DESCRICOES_ARQUIVO]
    print(f'indice-dados.json: {len(arquivos)} arquivos, '
          f'{indice["total_bytes"]} bytes'
          + (f'; SEM descrição própria: {sem_descricao}'
             if sem_descricao else '; todos com descrição própria'))


if __name__ == '__main__':
    main()
