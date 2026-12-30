#!/usr/bin/env python3
"""Montagem do frescor por fonte (data/frescor.json) a partir do
data/status.json. Função pura, sem leitura nem gravação de arquivo:
quem lê e grava é scripts/gerar_frescor.py (rodado pelos coletores a
cada rodada, v1.21.1) e scripts/gerar_canonico.py (montagem local de
versão, que usa esta mesma função para nunca divergir).

Por que existe (v1.21.1, 30/12/2026): até a v1.21 o frescor só era
gerado pelo gerar_canonico.py, na montagem local das versões. A
montagem da v1.21 leu a cópia local de status.json, congelada em
23/12/2026, e o zip publicado regrediu o frescor do site para 23/12
embora o status do repositório já estivesse em 29/12. A partir desta
versão o frescor é derivado do status do próprio repositório ao fim
de cada rodada de coleta, e data/frescor.json fica fora do zip de
publicação (ver scripts/conferir_publicacao.py, lista VOLATEIS).

Regra do frescor: cada fonte tem carimbo próprio. Fonte atrasada
aparece como atrasada; nenhum carimbo único de plataforma esconde
fonte parada. Fonte presente no status entra com o estado gravado
pelo coletor; fonte ausente não é inventada.
"""

CADENCIAS = {
    'ana': 'diário, com o fechamento do dia anterior também na coleta rápida',
    'cemaden': 'horário', 'cemaden_diario': 'diário',
    'cetesb_ar': 'diário', 'cptec': 'horário', 'era5': 'diário',
    'inmet_avisos': 'horário', 'inpe_focos': 'diário', 'oni': 'mensal',
    'ons': 'diário', 'openmeteo': 'horário', 'previsao_inmet': 'horário',
    'saeg': 'mensal', 'sibh': 'diário', 'siconfi': 'mensal', 'bcb': 'diário',
}


def montar_frescor(status, agora):
    """status: dict de data/status.json. agora: carimbo ISO (BRT).

    Devolve o objeto de data/frescor.json, fontes ordenadas por nome,
    com estado, última coleta com sucesso, última tentativa, cadência
    declarada, falhas seguidas e detalhe de cada fonte do status."""
    frescor = {'meta': {'gerado_em': agora,
                        'fonte': 'data/status.json (coletores autônomos)',
                        'regra': 'Cada fonte tem carimbo próprio. Fonte atrasada aparece como atrasada; nenhum carimbo único de plataforma esconde fonte parada.',
                        'gerador': 'scripts/gerar_frescor.py, ao fim de cada rodada dos coletores, do status do próprio repositório (v1.21.1)'},
               'fontes': []}
    for nome, f in sorted((status.get('fontes') or {}).items()):
        frescor['fontes'].append({
            'fonte': nome, 'estado': f.get('status'),
            'ultima_coleta_ok': f.get('ultima_coleta_ok'),
            'ultima_tentativa': f.get('ultima_tentativa'),
            'cadencia_declarada': CADENCIAS.get(nome, 'declarada no coletor'),
            'falhas_seguidas': f.get('falhas_seguidas'),
            'detalhe': f.get('detalhe')})
    return frescor
