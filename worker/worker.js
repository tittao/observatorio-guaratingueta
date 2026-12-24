/*
 * Observatório de Guaratinguetá — intermediário da página "Pergunte aos dados".
 *
 * Cloudflare Worker: guarda a chave do Gemini em segredo (GEMINI_API_KEY),
 * monta o contexto factual a partir dos JSONs públicos do site e responde
 * às perguntas. O visitante não precisa de chave nenhuma.
 *
 * Variáveis opcionais (Settings > Variables no painel da Cloudflare):
 *   GEMINI_MODEL   modelo do Gemini (padrão: gemini-3.8-flash)
 *   SITE_BASE      base pública do site (padrão abaixo)
 * Segredo obrigatório:
 *   GEMINI_API_KEY chave criada no Google AI Studio
 * KV opcional: vincule um namespace KV com o nome LIMITE para o limite de
 * 20 perguntas por IP por dia persistir entre instâncias. Sem KV, vale um
 * limite por minuto em memória (mais fraco, mas funcional).
 */
const ORIGENS_PERMITIDAS = [
  'https://tittao.github.io',
  'http://localhost:8000',
  'http://127.0.0.1:8000'
];
const LIMITE_DIA = 20;
const LIMITE_MINUTO_SEM_KV = 5;
const MAX_PERGUNTA = 2000;
const MAX_HISTORICO_ITENS = 20;
const MAX_HISTORICO_CHARS = 20000;
const ARQUIVOS = ['chuva', 'rios', 'clima', 'cemaden', 'alertas', 'reservatorios', 'territorio', 'catalogo', 'planos', 'fontes'];

const memoriaMinuto = new Map(); // ip -> [timestamps]
let cacheContexto = null;        // {texto, quando}
const CACHE_MS = 30 * 60 * 1000;

function cors(origem) {
  return {
    'Access-Control-Allow-Origin': origem,
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Vary': 'Origin'
  };
}
function jsonResposta(obj, status, origem) {
  return new Response(JSON.stringify(obj), {
    status, headers: {'Content-Type': 'application/json; charset=utf-8', ...cors(origem)}
  });
}

async function verificarLimite(env, ip) {
  const hoje = new Date().toISOString().slice(0, 10);
  if (env.LIMITE) {
    const chave = `ia:${hoje}:${ip}`;
    const atual = parseInt(await env.LIMITE.get(chave) || '0', 10);
    if (atual >= LIMITE_DIA)
      return `Limite diário atingido (${LIMITE_DIA} perguntas por pessoa). Tente de novo amanhã; as demais telas da ferramenta seguem disponíveis.`;
    await env.LIMITE.put(chave, String(atual + 1), {expirationTtl: 36 * 3600});
    return null;
  }
  const agora = Date.now();
  const lista = (memoriaMinuto.get(ip) || []).filter(t => agora - t < 60000);
  if (lista.length >= LIMITE_MINUTO_SEM_KV)
    return 'Muitas perguntas em pouco tempo. Aguarde um minuto e tente de novo.';
  lista.push(agora); memoriaMinuto.set(ip, lista);
  return null;
}

async function contexto(env) {
  if (cacheContexto && Date.now() - cacheContexto.quando < CACHE_MS) return cacheContexto.texto;
  const base = (env.SITE_BASE || 'https://tittao.github.io/observatorio-guaratingueta').replace(/\/$/, '');
  const vals = await Promise.all(ARQUIVOS.map(async nome => {
    const r = await fetch(`${base}/data/${nome}.json`, {cf: {cacheTtl: 1800}});
    if (!r.ok) throw new Error(`dados indisponíveis (${nome}.json, HTTP ${r.status})`);
    return r.json();
  }));
  const D = Object.fromEntries(ARQUIVOS.map((n, i) => [n, vals[i]]));
  const texto = montarContextoIA(D);
  cacheContexto = {texto, quando: Date.now()};
  return texto;
}

export default {
  async fetch(request, env) {
    const origem = request.headers.get('Origin') || '';
    if (!ORIGENS_PERMITIDAS.includes(origem))
      return jsonResposta({erro: 'Origem não permitida.'}, 403, ORIGENS_PERMITIDAS[0]);
    if (request.method === 'OPTIONS') return new Response(null, {status: 204, headers: cors(origem)});
    if (request.method !== 'POST')
      return jsonResposta({erro: 'Use POST com {pergunta, historico}.'}, 405, origem);
    if (!env.GEMINI_API_KEY)
      return jsonResposta({erro: 'Assistente ainda não configurado: falta o segredo GEMINI_API_KEY no Worker.'}, 503, origem);

    let corpo;
    try { corpo = await request.json(); }
    catch { return jsonResposta({erro: 'Corpo inválido: esperado JSON {pergunta, historico}.'}, 400, origem); }
    const pergunta = String(corpo.pergunta || '').trim();
    if (!pergunta) return jsonResposta({erro: 'Pergunta vazia.'}, 400, origem);
    if (pergunta.length > MAX_PERGUNTA)
      return jsonResposta({erro: `Pergunta longa demais (máximo ${MAX_PERGUNTA} caracteres). Resuma e tente de novo.`}, 400, origem);
    let historico = Array.isArray(corpo.historico) ? corpo.historico : [];
    historico = historico
      .filter(m => m && (m.role === 'user' || m.role === 'assistant') && typeof m.content === 'string')
      .slice(-MAX_HISTORICO_ITENS);
    let total = 0;
    historico = historico.filter(m => (total += m.content.length) <= MAX_HISTORICO_CHARS);

    const ip = request.headers.get('CF-Connecting-IP') || 'desconhecido';
    const bloqueio = await verificarLimite(env, ip);
    if (bloqueio) return jsonResposta({erro: bloqueio}, 429, origem);

    try {
      const sistema = await contexto(env);
      const modelos = env.GEMINI_MODEL ? [env.GEMINI_MODEL] : ['gemini-3.8-flash', 'gemini-flash-latest', 'gemini-3.8-flash-lite', 'gemini-flash-lite-latest', 'gemini-pro-latest'];
      let r;
      for (let tentativa = 0; tentativa < modelos.length * 2; tentativa++) {
        const modelo = modelos[Math.floor(tentativa / 2)];
        if (tentativa % 2) await new Promise(res => setTimeout(res, 3000));
        r = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(modelo)}:generateContent`,
        {method: 'POST',
         headers: {'Content-Type': 'application/json', 'x-goog-api-key': env.GEMINI_API_KEY},
         body: JSON.stringify({
           systemInstruction: {parts: [{text: sistema}]},
           contents: [...historico.map(m => ({role: m.role === 'assistant' ? 'model' : 'user',
                                               parts: [{text: m.content}]})),
                      {role: 'user', parts: [{text: pergunta}]}],
           generationConfig: {temperature: 0.2, maxOutputTokens: 2048}
         })});
        if (r.ok || (r.status !== 503 && r.status !== 429)) break;
      }
      const j = await r.json().catch(() => ({}));
      if (!r.ok) {
        const msg = (j.error && j.error.message) || ('HTTP ' + r.status);
        const amigavel = (r.status === 429 || r.status === 503)
          ? 'O assistente está com demanda alta no momento (faixa gratuita). Tente de novo em alguns minutos.'
          : `Falha no provedor de IA: ${msg}`;
        return jsonResposta({erro: amigavel}, 502, origem);
      }
      const resposta = ((j.candidates || [])[0]?.content?.parts || []).map(p => p.text || '').join('').trim();
      if (!resposta) return jsonResposta({erro: 'A IA não devolveu resposta. Reformule a pergunta.'}, 502, origem);
      return jsonResposta({resposta}, 200, origem);
    } catch (e) {
      return jsonResposta({erro: 'Falha ao consultar os dados ou a IA: ' + e.message}, 502, origem);
    }
  }
};

/* ===== Contexto factual (mesma lógica que a página montava no navegador) ===== */
function resumoMeta(nome, d) {
  const m = d && d.meta; if (!m) return '';
  return `\n[${nome}] Fonte: ${m.fonte}. Período: ${m.periodo}. Cobertura: ${m.cobertura}. Ressalvas: ${m.ressalvas || ''} Gerado em: ${m.gerado_em || '—'}.`;
}
function montarContextoIA(D) {
  const {chuva, rios, clima, cemaden: cem, alertas, reservatorios: reserv, territorio: terr, catalogo} = D;
  const p = [];
  p.push('Você é o assistente do Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá (SP). '
    + 'Responda SOMENTE com base nos dados abaixo, que são o conteúdo atual da ferramenta. '
    + 'Cite sempre a fonte e o período/cobertura do dado usado. Se o dado pedido não estiver abaixo, diga claramente que ele não existe na ferramenta e, se souber pelo catálogo, qual conjunto seria necessário. '
    + 'Nunca invente número, data, estação ou norma. Dia sem leitura não é zero. ERA5 e normais climate-data.org são modelo, rotule como modelo. '
    + 'Previsão não é medição. Quando fizer conta (soma, média, diferença, percentual), mostre os valores de entrada. '
    + 'Responda em português, direto e factual, com tabelas quando ajudar. '
    + 'NUNCA use LaTeX, cifrão ($) nem códigos de fórmula (como \\text{} ou \\frac{}): escreva contas em texto comum, por exemplo "582,14 m menos 572,53 m igual a 9,61 m".');
  p.push(resumoMeta('chuva', chuva));
  p.push('CHUVA ANA 58204000 — atual: ' + JSON.stringify(chuva.atual));
  p.push('CHUVA — totais por ano: ' + JSON.stringify(chuva.anos));
  p.push('CHUVA — meses (últimos 24): ' + JSON.stringify(chuva.meses.slice(-24)));
  p.push('CHUVA — normais mensais modeladas: ' + JSON.stringify(chuva.normais));
  p.push('CHUVA — climatologia mensal da série: ' + JSON.stringify(chuva.climatologia_mensal));
  p.push('CHUVA — maiores dias: ' + JSON.stringify(chuva.extremos_diarios.slice(0, 10)));
  p.push('CHUVA — janelas recordes: ' + JSON.stringify(chuva.janelas_recordes));
  p.push('CHUVA — sequências: chuvosa ' + JSON.stringify(chuva.sequencia_chuvosa) + '; seca ' + JSON.stringify(chuva.sequencia_seca)
    + '; distribuição diária ' + JSON.stringify(chuva.distribuicao_diaria));
  const semSerie = o => Object.fromEntries(Object.entries(o).filter(([k]) => !k.startsWith('serie')));
  p.push('\n[rios] Paraíba e Piagui: ANA; Mottas/Rio Comprido: SP Águas/SIBH.');
  p.push('RIO PARAÍBA: ' + JSON.stringify(semSerie(rios.paraiba)));
  p.push('RIO PIAGUI: ' + JSON.stringify(semSerie(rios.piagui)));
  for (const [cod, v] of Object.entries(rios.sibh)) p.push(`SIBH ${cod}: ` + JSON.stringify(semSerie(v)));
  p.push(resumoMeta('cemaden', cem));
  p.push('CEMADEN — acumulados correntes: ' + JSON.stringify(cem.acumulados_atuais));
  for (const [nome, e] of Object.entries(cem.estacoes)) {
    const porAno = {};
    for (const [data, mm, leit] of (e.serie_diaria || [])) { const ano = data.slice(0, 4);
      porAno[ano] = porAno[ano] || {total_mm: 0, leituras: 0, dias: 0};
      porAno[ano].total_mm += mm || 0; porAno[ano].leituras += leit || 0; porAno[ano].dias++; }
    p.push(`CEMADEN ${nome} (cód. ${e.cod}) — total por ano calculado da série diária guardada: `
      + Object.entries(porAno).map(([ano, v]) => `${ano}: ${v.total_mm.toFixed(1)} mm, ${v.leituras} leituras, ${v.dias} dias`).join('; '));
  }
  p.push(resumoMeta('clima', clima));
  p.push('CLIMA — ERA5 atual (modelo): ' + JSON.stringify(clima.era5_atual)
    + '; climatologia mensal ERA5: ' + JSON.stringify(clima.era5_climatologia_mensal)
    + '; extremos ERA5: ' + JSON.stringify(clima.era5_extremos));
  p.push('ENSO/ONI atual: ' + JSON.stringify(clima.oni_atual) + '; recentes: ' + JSON.stringify(clima.oni_recente.slice(-8)));
  p.push('QUALIDADE DO AR CETESB (últimos boletins guardados): ' + JSON.stringify(clima.qualidade_ar.slice(-10)));
  p.push('QUEIMADAS INPE: ' + JSON.stringify(clima.queimadas));
  p.push('PREVISÃO GUARDADA CPTEC: ' + JSON.stringify(clima.previsao_cptec) + '; INMET: ' + JSON.stringify(clima.previsao_inmet));
  p.push(resumoMeta('alertas', alertas));
  p.push('AVISOS INMET VIGENTES: ' + JSON.stringify(alertas.inmet_vigentes.map(v =>
    ({descricao: v.descricao, severidade: v.severidade, inicio: v.inicio, fim: v.fim}))));
  p.push('INMET por fenômeno/severidade: ' + JSON.stringify(alertas.inmet_por_fenomeno_severidade)
    + '; por mês: ' + JSON.stringify(alertas.inmet_por_mes));
  p.push('DEFESA CIVIL SMS por tipo: ' + JSON.stringify(alertas.defesa_civil_por_tipo)
    + '; alertas CEMADEN registrados: ' + JSON.stringify(alertas.cemaden_alertas_registrados));
  p.push('ATLAS DE DESASTRES — totais: ' + JSON.stringify(alertas.atlas_totais) + '; registros: '
    + JSON.stringify(alertas.atlas.map(r => ({ano: r.ano, tipo: r.tipo || r.desastre, obitos: r.obitos,
      desabrigados: r.desabrigados, desalojados: r.desalojados}))));
  p.push(resumoMeta('reservatorios', reserv));
  for (const [cod, v] of Object.entries(reserv.reservatorios))
    p.push(`RESERVATÓRIO ${v.nome || cod}: ` + JSON.stringify(semSerie(v)));
  p.push('CORRELAÇÃO defluência×vazão em Guaratinguetá: ' + JSON.stringify(reserv.correlacao_defluencia_vazao_guaratingueta)
    + '; leitura: ' + reserv.leitura);
  p.push(resumoMeta('territorio', terr));
  p.push('TERRITÓRIO — contexto municipal: ' + JSON.stringify(terr.contexto_municipal)
    + '; IPVS 2022: ' + JSON.stringify(terr.ipvs_2022) + '; FBDS: ' + JSON.stringify(terr.fbds));
  const mb = terr.mapbiomas && (terr.mapbiomas.classes || terr.mapbiomas);
  if (mb) p.push('MAPBIOMAS — área por classe (ha), primeiro e último ano da série: ' + Object.values(mb)
    .filter(c => c && c.serie).map(c => `${c.nivel2 || c.nome || c.classe_id}: ${c.serie[0][0]}=${c.serie[0][1]} ha → ${c.serie.at(-1)[0]}=${c.serie.at(-1)[1]} ha`).join('; '));
  if (D.planos) {
    p.push('PLANOS MUNICIPAIS — responda sobre eles citando documento e página. Conteúdo: ' + JSON.stringify(D.planos));
    p.push('Regra dos planos: os limiares do PLANCON Tamandaré são em metros de régua local (8–10 m) e NÃO são comparáveis à cota SIBH (~572 m) sem conversão; nunca afirme que um estado oficial do plano foi atingido a partir da cota. O PMMA não tem meta numérica nem linha de base única de cobertura; apresente as fontes lado a lado.');
  }
  if (D.fontes) {
    const f = D.fontes;
    p.push('\n[fontes capturadas dez/2026] Versão ' + f.versao + ', gerado em ' + f.gerado_em
      + '. São retratos datados de fontes públicas; cite a fonte e o período de cada bloco.');
    p.push('UNIDADES DE CONSERVAÇÃO: ' + JSON.stringify(f.unidades_conservacao));
    p.push('COMUNIDADE FCU IBGE 2022: ' + JSON.stringify(f.fcu));
    p.push('OTTOBACIAS ANA (resumo): ' + JSON.stringify({meta: f.ottobacias.meta, total: f.ottobacias.total,
      area_km2: f.ottobacias.area_km2, nivel5: f.ottobacias.nivel5, maiores_cursos: f.ottobacias.maiores_cursos}));
    p.push('QUALIDADE DA ÁGUA CETESB (captação e Paraíba vizinho): ' + JSON.stringify(f.qualidade_cetesb));
    p.push('SAEG qualidade mensal da água distribuída (últimos 6 meses): '
      + JSON.stringify(f.saeg.qualidade_mensal.slice(-6)) + '; meta: ' + JSON.stringify(f.saeg.meta));
    p.push('SAEG prazos da Carta de Serviços: ' + JSON.stringify(f.saeg.servicos)
      + '; tarifa: ' + f.saeg.tarifa);
    p.push('ACEVP/Mapas do Vale 2026 (agregados): ' + JSON.stringify({meta: f.acevp.meta,
      agregados: f.acevp.agregados, cruzamentos_chave: f.acevp.cruzamentos_chave}));
    p.push('INVENTÁRIO FLORESTAL 2020: ' + JSON.stringify(f.inventario_florestal));
    p.push('RISCO IG 2012: ' + JSON.stringify(f.risco_ig));
    p.push('RESTAURAÇÃO (déficit RL, prioridades): ' + JSON.stringify(f.restauracao));
    p.push('ESTAÇÕES SNIRH (inventário; séries das novas NÃO baixadas): ' + JSON.stringify({
      meta: f.estacoes_snirh.meta, calha_paraiba: f.estacoes_snirh.calha_paraiba,
      total: f.estacoes_snirh.lista.length, series_baixadas: f.estacoes_snirh.series_baixadas}));
    p.push('LINHA DE BASE 2019 (esgoto/vegetação): ' + JSON.stringify(f.linha_base_2019));
    p.push('TAMANDARÉ FEV/2024 (chuva da época): ' + JSON.stringify(f.tamandare_fev2024));
    p.push('Regras das fontes capturadas: '
      + 'APA é unidade de uso sustentável, não parque fechado: moradia e agricultura continuam, com regras próprias e, em alguns casos, autorização do ICMBio. '
      + 'Nunca afirme que um imóvel específico pode ou não construir: oriente consultar a camada de UCs nos Mapas, a Prefeitura e o ICMBio. '
      + 'Qualidade da água: distingua rio na captação (CETESB IQA/IAP) de água tratada na rede (SAEG mensal); cite mês/ano. '
      + 'Restauração: potencial ACEVP é modelo de priorização, não obrigação do imóvel; déficit de Reserva Legal é estimativa regional do plano UGRHI 02. '
      + 'Estações SNIRH novas são só inventário: não invente série nem propagação de cheia estação a estação. '
      + 'Bairros oficiais não estão na ferramenta: Meu bairro usa setor censitário e pontos conhecidos.');
  }
  p.push(resumoMeta('catalogo', catalogo));
  p.push('CATÁLOGO de tabelas do banco: ' + JSON.stringify(catalogo.tabelas));
  p.push('\nLimite conhecido: as séries diárias/horárias completas não vão neste contexto; vão os resumos acima. '
    + 'Se a pergunta exigir um dia específico fora dos resumos, diga que esse recorte não está no contexto enviado e oriente a tela correspondente da ferramenta.');
  return p.join('\n');
}
