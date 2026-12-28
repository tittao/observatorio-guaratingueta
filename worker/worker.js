/*
 * Observatório de Guaratinguetá — intermediário do "Pergunte aos dados".
 * v1.5 Beta (28/12/2026). Autor: Cristoferson Vila Nova Fontes. Licença MIT.
 *
 * Cloudflare Worker: guarda a chave do Gemini em segredo (GEMINI_API_KEY),
 * monta contexto factual EM CAMADAS a partir dos JSON públicos do site e
 * responde. O visitante não precisa de chave.
 *
 * Por que camadas (correção do HTTP 524 de 23/12/2026): enviar a base
 * inteira (~47 mil caracteres e crescendo) fazia o modelo demorar além do
 * limite da conexão. Agora vai sempre um núcleo curto (regras + situação
 * atual + avisos) e só os blocos temáticos que a pergunta pede, com teto
 * de caracteres. Modelo rápido primeiro, no máximo 3 tentativas com
 * tempo limite por tentativa, e erro sempre em mensagem amigável.
 *
 * Variáveis opcionais: GEMINI_MODEL (modelo preferido; a lista de
 * fallback abaixo continua valendo depois dele — fixar um modelo só
 * foi o que o wrangler.toml fazia e perdia o fallback), SITE_BASE.
 * Segredo obrigatório: GEMINI_API_KEY.
 * Limite da IA, coerente com o anunciado: COM o KV LIMITE, 20
 * perguntas/IP/dia persistentes. SEM KV, não há teto diário: vale só
 * 5 perguntas/minuto/IP em memória (some a cada reinício do Worker).
 * Quem anuncia "20/dia" sem KV está prometendo o que não aplica.
 *
 * POST /correcao (v1.3): janela flutuante "proponha a correção" do site.
 * Envia e-mail ao autor via Resend. Segredo: RESEND_API_KEY.
 * Variáveis: CORRECAO_DESTINO (e-mail que recebe) e CORRECAO_REMETENTE
 * (remetente verificado no Resend; sem domínio próprio, usar
 * onboarding@resend.dev só entrega para o e-mail dono da conta Resend).
 * Sem segredo configurado, responde 503 com mensagem clara e o site
 * mantém o texto da pessoa no formulário. Anti-spam: origem permitida,
 * tamanho máximo por campo e limite de 5 envios/IP/dia (KV) ou
 * 2/minuto em memória.
 */
const ORIGENS_PERMITIDAS = [
  'https://tittao.github.io',
  'http://localhost:8000',
  'http://127.0.0.1:8000'
];
const LIMITE_DIA = 20;
const LIMITE_MINUTO_SEM_KV = 5;
const MAX_PERGUNTA = 2000;
const MAX_HISTORICO_ITENS = 12;
const MAX_HISTORICO_CHARS = 8000;
const MAX_CONTEXTO_CHARS = 18000;
const TIMEOUT_TENTATIVA_MS = 20000;
const ARQUIVOS = ['chuva', 'rios', 'clima', 'cemaden', 'alertas', 'reservatorios',
  'territorio', 'catalogo', 'planos', 'fontes', 'indicadores'];
const OPCIONAIS = new Set(['indicadores']); // 404 não derruba o assistente

const memoriaMinuto = new Map();
let cacheDados = null; // {D, quando}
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

async function dadosDoSite(env) {
  if (cacheDados && Date.now() - cacheDados.quando < CACHE_MS) return cacheDados.D;
  const base = (env.SITE_BASE || 'https://tittao.github.io/observatorio-guaratingueta').replace(/\/$/, '');
  const vals = await Promise.all(ARQUIVOS.map(async nome => {
    const r = await fetch(`${base}/data/${nome}.json`, {cf: {cacheTtl: 1800}});
    if (!r.ok) {
      if (OPCIONAIS.has(nome)) return null;
      throw new Error(`dados indisponíveis (${nome}.json)`);
    }
    return r.json();
  }));
  const D = Object.fromEntries(ARQUIVOS.map((n, i) => [n, vals[i]]));
  cacheDados = {D, quando: Date.now()};
  return D;
}

export default {
  async fetch(request, env) {
    const origem = request.headers.get('Origin') || '';
    if (!ORIGENS_PERMITIDAS.includes(origem))
      return jsonResposta({erro: 'Origem não permitida.'}, 403, ORIGENS_PERMITIDAS[0]);
    if (request.method === 'OPTIONS') return new Response(null, {status: 204, headers: cors(origem)});
    if (request.method !== 'POST')
      return jsonResposta({erro: 'Use POST com {pergunta, historico}.'}, 405, origem);
    if (new URL(request.url).pathname === '/correcao')
      return receberCorrecao(request, env, origem);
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
      const D = await dadosDoSite(env);
      const sistema = montarContextoIA(D, pergunta);
      /* Modelo rápido primeiro; no máximo 3 tentativas no total, cada uma
         com tempo limite próprio para nunca estourar a conexão (524). */
      // GEMINI_MODEL, se definido, é só o preferido: o fallback segue
      // depois dele (nunca um modelo único sem alternativa).
      const fallback = ['gemini-flash-lite-latest', 'gemini-3.8-flash-lite',
                        'gemini-flash-latest', 'gemini-3.8-flash'];
      const modelos = env.GEMINI_MODEL
        ? [env.GEMINI_MODEL, ...fallback.filter(m => m !== env.GEMINI_MODEL)]
        : fallback;
      let ultimaFalha = null;
      for (let tentativa = 0; tentativa < Math.min(3, modelos.length); tentativa++) {
        const modelo = modelos[tentativa];
        try {
          const ctrl = new AbortController();
          const timer = setTimeout(() => ctrl.abort(), TIMEOUT_TENTATIVA_MS);
          const r = await fetch(
            `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(modelo)}:generateContent`,
            {method: 'POST', signal: ctrl.signal,
             headers: {'Content-Type': 'application/json', 'x-goog-api-key': env.GEMINI_API_KEY},
             body: JSON.stringify({
               systemInstruction: {parts: [{text: sistema}]},
               contents: [...historico.map(m => ({role: m.role === 'assistant' ? 'model' : 'user',
                                                   parts: [{text: m.content}]})),
                          {role: 'user', parts: [{text: pergunta}]}],
               generationConfig: {temperature: 0.2, maxOutputTokens: 1536}
             })});
          clearTimeout(timer);
          const j = await r.json().catch(() => ({}));
          if (r.ok) {
            const resposta = ((j.candidates || [])[0]?.content?.parts || [])
              .map(p => p.text || '').join('').trim();
            if (resposta) return jsonResposta({resposta}, 200, origem);
            ultimaFalha = 'vazia';
            continue;
          }
          ultimaFalha = r.status;
          if (r.status !== 429 && r.status !== 503 && r.status !== 404) break;
        } catch (e) {
          ultimaFalha = e.name === 'AbortError' ? 'tempo' : 'rede';
        }
      }
      const amigavel = ultimaFalha === 'tempo'
        ? 'O assistente demorou demais para responder desta vez. Tente de novo, se puder com a pergunta mais curta — as telas da ferramenta seguem com todos os dados.'
        : 'O assistente está com demanda alta no momento (faixa gratuita). Tente de novo em alguns minutos.';
      return jsonResposta({erro: amigavel}, 502, origem);
    } catch (e) {
      return jsonResposta({erro: 'Não consegui consultar os dados da ferramenta agora. Tente de novo em alguns minutos.'}, 502, origem);
    }
  }
};


/* ===== Correção proposta pelo visitante (v1.3) ===== */
const MAX_CORRECAO = {pagina: 200, dado: 300, texto: 3000, fonte: 500, contato: 200};
async function receberCorrecao(request, env, origem) {
  if (!env.RESEND_API_KEY || !env.CORRECAO_DESTINO)
    return jsonResposta({erro: 'O envio de correções ainda está sendo configurado. '
      + 'Guarde seu texto e tente de novo em alguns dias — ou envie para cristoferson@guaratingueta.sp.gov.br.'}, 503, origem);
  let corpo;
  try { corpo = await request.json(); }
  catch { return jsonResposta({erro: 'Mensagem inválida.'}, 400, origem); }
  const campo = (nome) => String(corpo[nome] || '').trim().slice(0, MAX_CORRECAO[nome]);
  const dados = Object.fromEntries(Object.keys(MAX_CORRECAO).map(n => [n, campo(n)]));
  if (!dados.texto) return jsonResposta({erro: 'Escreva a correção proposta antes de enviar.'}, 400, origem);
  if (dados.contato && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(dados.contato))
    return jsonResposta({erro: 'E-mail de contato inválido; corrija ou deixe em branco.'}, 400, origem);
  const ip = request.headers.get('CF-Connecting-IP') || 'desconhecido';
  const hoje = new Date().toISOString().slice(0, 10);
  if (env.LIMITE) {
    const chave = `correcao:${hoje}:${ip}`;
    const atual = parseInt(await env.LIMITE.get(chave) || '0', 10);
    if (atual >= 5) return jsonResposta({erro: 'Limite de envios de hoje atingido. Obrigado pelas contribuições; tente amanhã.'}, 429, origem);
    await env.LIMITE.put(chave, String(atual + 1), {expirationTtl: 36 * 3600});
  } else {
    const agora = Date.now();
    const lista = (memoriaMinuto.get('correcao:' + ip) || []).filter(t => agora - t < 60000);
    if (lista.length >= 2) return jsonResposta({erro: 'Muitos envios em pouco tempo. Aguarde um minuto.'}, 429, origem);
    lista.push(agora); memoriaMinuto.set('correcao:' + ip, lista);
  }
  const texto = [
    'Correção proposta pelo site do Observatório de Guaratinguetá', '',
    'Página: ' + (dados.pagina || 'não informada'),
    'Dado ou informação: ' + (dados.dado || 'não informado'), '',
    dados.texto, '',
    'Fonte que sustenta: ' + (dados.fonte || 'não informada'),
    'Contato para resposta: ' + (dados.contato || 'não informado'),
  ].join('\n');
  try {
    const r = await fetch('https://api.resend.com/emails', {method: 'POST',
      headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + env.RESEND_API_KEY},
      body: JSON.stringify({
        from: env.CORRECAO_REMETENTE || 'Observatório de Guaratinguetá <onboarding@resend.dev>',
        to: [env.CORRECAO_DESTINO],
        ...(dados.contato ? {reply_to: dados.contato} : {}),
        subject: 'Observatório — correção proposta: ' + (dados.dado || dados.pagina || 'sem título').slice(0, 80),
        text: texto})});
    if (!r.ok) return jsonResposta({erro: 'O serviço de envio recusou a mensagem agora. Tente de novo em alguns minutos.'}, 502, origem);
    return jsonResposta({ok: true}, 200, origem);
  } catch (e) {
    return jsonResposta({erro: 'Não consegui enviar agora. Tente de novo em alguns minutos.'}, 502, origem);
  }
}

/* ===== Contexto em camadas =====
   Núcleo sempre presente; blocos temáticos só quando a pergunta pede.
   Sem palavra-chave reconhecida, vão os blocos mais prováveis (chuva,
   alertas, rios) — melhor responder o básico que estourar o tempo. */
const TEMAS = [
  ['chuva', /chuva|choveu|pluvi|precipita|mm\b|recorde|seca|estiagem|el ni|la ni|oni/i],
  ['rios', /rio|para[íi]ba|piagui|mottas|motas|barragem|represa|reservat|deflu|vaz[ãa]o|cota|n[íi]vel|tamandar/i],
  ['clima', /temperatura|calor|frio|umidade|vento|previs[ãa]o|tempo (hoje|amanh)|ar\b|polui|queimada|fogo/i],
  ['alertas', /alerta|aviso|inmet|defesa civil|desastre|enchente|alagamento|inunda|risco/i],
  ['territorio', /popula|territ[óo]rio|bairro|setor|vulnerab|ipvs|censo|favela|mata|floresta|app\b|apa\b|uc\b|restaura|mapbiomas/i],
  ['planos', /plano|pmma|plancon|macrodrenagem|abastecimento|saeg|perdas|capta|obra|meta/i],
  ['fontes', /[áa]gua|qualidade|esgoto|nascente|corredor|reserva legal|esta[çc][ãa]o/i],
  ['indicadores', /escola|educa|sa[úu]de|hospital|ubs|posto|cras|creas|seguran|crime|furto|roubo|emprego|empresa|pavimenta|rua|asfalto|[ôo]nibus|ilumina|lixo|coleta|zoneamento|loteamento|arboriz|fauna|flora|raio|indicador|estudo|unesp/i],
];
function avisosPorData(alertas) {
  const agora = Date.now();
  // inicio/fim sem fuso são horário local (BRT, UTC-3): anexar o offset
  // antes de comparar; com Z/offset, o Date já converte.
  const instante = s => {
    if (!s) return NaN;
    const texto = String(s).replace(' ', 'T');
    return Date.parse(/(Z|[+-]\d{2}:?\d{2})$/.test(texto) ? texto : texto + '-03:00');
  };
  const resumo = v => ({descricao: v.descricao, severidade: v.severidade,
                        inicio: v.inicio, fim: v.fim});
  const lista = (alertas && alertas.inmet_vigentes) || [];
  return {
    vigentes: lista.filter(v => instante(v.inicio) <= agora && agora <= instante(v.fim)).map(resumo),
    futuros: lista.filter(v => instante(v.inicio) > agora).map(resumo),
  };
}
function resumoMeta(nome, d) {
  const m = d && d.meta; if (!m) return '';
  return `[${nome}] Fonte: ${m.fonte}. Período: ${m.periodo}. Cobertura: ${m.cobertura}. Ressalvas: ${m.ressalvas || ''} Gerado em: ${m.gerado_em || '—'}.`;
}
const semSerie = o => o && Object.fromEntries(Object.entries(o).filter(([k]) => !k.startsWith('serie')));
const J = o => JSON.stringify(o ?? null);

function montarContextoIA(D, pergunta) {
  const {chuva, rios, clima, cemaden: cem, alertas, reservatorios: reserv,
    territorio: terr, catalogo, planos, fontes, indicadores} = D;
  const blocos = {};
  blocos.nucleo = [
    'Você é o assistente do Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá (SP). '
    + 'Responda SOMENTE com base nos dados abaixo. Cite fonte e período/cobertura do dado usado. '
    + 'Se o dado não estiver abaixo, diga que ele não está neste recorte e oriente a tela da ferramenta. '
    + 'Nunca invente número, data, estação ou norma. Dia sem leitura não é zero. ERA5, Open-Meteo e normais são modelo, rotule. '
    + 'Previsão não é medição. Percentil é da própria série, não cota de alerta. '
    + 'Limiares do PLANCON Tamandaré são régua local (8–10 m), não comparáveis à cota SIBH (~572 m). '
    + 'PMMA e macrodrenagem não têm meta numérica: não invente meta. Estudo acadêmico é estudo, cite autor/ano. '
    + 'Ao fazer conta, mostre os valores de entrada. Português direto e factual, tabelas quando ajudar. '
    + 'NUNCA use LaTeX nem cifrão: contas em texto comum.',
    'SITUAÇÃO ATUAL — chuva ANA: ' + J(chuva && chuva.atual),
    // inmet_vigentes traz vigentes E futuros conhecidos: filtrar pela
    // data de agora (inicio/fim em BRT) antes de chamar de vigente.
    'AVISOS INMET VIGENTES AGORA: ' + J(avisosPorData(alertas).vigentes),
    'AVISOS INMET FUTUROS (ainda não vigentes): ' + J(avisosPorData(alertas).futuros),
    'CEMADEN acumulados correntes: ' + J(cem && cem.acumulados_atuais),
  ].join('\n');
  blocos.chuva = [resumoMeta('chuva', chuva),
    'Totais por ano: ' + J(chuva.anos),
    'Meses (últimos 24): ' + J(chuva.meses.slice(-24)),
    'Normais mensais modeladas: ' + J(chuva.normais),
    'Climatologia mensal da série: ' + J(chuva.climatologia_mensal),
    'Maiores dias: ' + J(chuva.extremos_diarios.slice(0, 10)),
    'Janelas recordes: ' + J(chuva.janelas_recordes),
    'ENSO/ONI atual: ' + J(clima.oni_atual) + '; recentes: ' + J(clima.oni_recente.slice(-8)),
  ].join('\n');
  blocos.rios = ['[rios] Paraíba e Piagui: ANA; Mottas/Rio Comprido: SP Águas/SIBH.',
    'PARAÍBA: ' + J(semSerie(rios.paraiba)),
    'PIAGUI: ' + J(semSerie(rios.piagui)),
    ...Object.entries(rios.sibh).map(([cod, v]) => `SIBH ${cod}: ` + J(semSerie(v))),
    resumoMeta('reservatorios', reserv),
    ...Object.entries(reserv.reservatorios).map(([cod, v]) => `RESERVATÓRIO ${v.nome || cod}: ` + J(semSerie(v))),
    'Correlação defluência×vazão: ' + J(reserv.correlacao_defluencia_vazao_guaratingueta) + '; ' + reserv.leitura,
  ].join('\n');
  blocos.clima = [resumoMeta('clima', clima),
    'ERA5 atual (modelo): ' + J(clima.era5_atual),
    'Climatologia ERA5: ' + J(clima.era5_climatologia_mensal) + '; extremos: ' + J(clima.era5_extremos),
    'Qualidade do ar CETESB (últimos): ' + J(clima.qualidade_ar.slice(-10)),
    'Queimadas INPE: ' + J(clima.queimadas),
    'Previsão guardada CPTEC: ' + J(clima.previsao_cptec) + '; INMET: ' + J(clima.previsao_inmet),
  ].join('\n');
  blocos.alertas = [resumoMeta('alertas', alertas),
    'INMET por fenômeno/severidade: ' + J(alertas.inmet_por_fenomeno_severidade)
      + '; por mês: ' + J(alertas.inmet_por_mes),
    'Defesa Civil SMS por tipo: ' + J(alertas.defesa_civil_por_tipo)
      + '; alertas CEMADEN: ' + J(alertas.cemaden_alertas_registrados),
    'Atlas de Desastres: ' + J(alertas.atlas_totais) + '; registros: '
      + J(alertas.atlas.map(r => ({ano: r.ano, tipo: r.tipo || r.desastre, obitos: r.obitos,
        desabrigados: r.desabrigados, desalojados: r.desalojados}))),
  ].join('\n');
  blocos.territorio = [resumoMeta('territorio', terr),
    'Contexto municipal: ' + J(terr.contexto_municipal) + '; IPVS 2022: ' + J(terr.ipvs_2022)
      + '; FBDS: ' + J(terr.fbds),
  ].join('\n');
  if (planos) blocos.planos = 'PLANOS MUNICIPAIS (cite documento e página): ' + J(planos);
  if (fontes) blocos.fontes = [
    '[fontes capturadas] retratos datados; cite fonte e período de cada bloco.',
    'UCs/APAs: ' + J(fontes.unidades_conservacao),
    'FCU IBGE: ' + J(fontes.fcu),
    'Qualidade da água CETESB: ' + J(fontes.qualidade_cetesb),
    'SAEG qualidade mensal (últimos 6): ' + J(fontes.saeg.qualidade_mensal.slice(-6)),
    'ACEVP agregados: ' + J({agregados: fontes.acevp.agregados, cruzamentos: fontes.acevp.cruzamentos_chave}),
    'Inventário Florestal 2020: ' + J(fontes.inventario_florestal),
    'Risco IG: ' + J(fontes.risco_ig),
    'Restauração: ' + J(fontes.restauracao),
    'APA é uso sustentável; nunca afirme que um imóvel específico pode ou não construir.',
  ].join('\n');
  if (indicadores) blocos.indicadores =
    '[indicadores municipais] educação, saúde, infraestrutura e cruzamentos; '
    + 'cite fonte/período de cada bloco e declare lacunas. ' + J(indicadores.resumo_ia || indicadores);
  blocos.catalogo = resumoMeta('catalogo', catalogo)
    + '\nCATÁLOGO de tabelas: ' + J(catalogo.tabelas);

  const pedidos = TEMAS.filter(([, re]) => re.test(pergunta)).map(([nome]) => nome);
  const ordem = ['nucleo', ...(pedidos.length ? pedidos : ['chuva', 'alertas', 'rios']), 'catalogo'];
  let texto = '';
  for (const nome of [...new Set(ordem)]) {
    if (!blocos[nome]) continue;
    if (texto.length + blocos[nome].length > MAX_CONTEXTO_CHARS && nome !== 'nucleo') continue;
    texto += (texto ? '\n\n' : '') + blocos[nome];
  }
  return texto.slice(0, MAX_CONTEXTO_CHARS);
}
