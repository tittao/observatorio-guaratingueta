/*
 * Observatório de Guaratinguetá — intermediário do "Pergunte aos dados".
 * v1.21 Beta (29/12/2026). Autor: Cristoferson Vila Nova Fontes. Licença MIT.
 * v1.21: auditoria metodológica sobre parecer técnico externo. Entram no
 * contexto o índice de risco hidro social por setor (data/risco-hidro-
 * social.json, pesos CRITIC publicados, ranking relativo por quintis) e
 * a síntese de prioridade de restauração de APP (data/restauracao-
 * prioridade.json). O núcleo declara o controle de qualidade
 * pluviométrico: mês suspeito de estação CEMADEN não é comparável, a
 * sequência seca da ANA já sai sem os dias suspeitos e percentil segue
 * sendo raridade estatística, nunca cota de alerta nem de inundação.
 * v1.20: revisão do autor sobre a v1.19. A vitrine de estudos passou a
 * exibir só estudo com dado exibido e comparado com a base atual (7 de
 * 47); os demais ficam na bibliografia técnica da página de Estudos e
 * não devem ser apresentados como dado da ferramenta. Valor ausente
 * nunca é "None": é lacuna declarada. Contexto de dados inalterado.
 * v1.19: a página piagui.html se chama O rio Piagui e a Barragem Piagui
 * (rio e barragem primeiro; arroz como dado complementar no fim); a
 * página Hoje ganhou cartões do Piagui (ANA 58212150), do último aviso
 * da Defesa Civil por SMS e da lua (cálculo astronômico declarado no
 * cartão, sem coletor na base); a vazão do Paraíba tem apresentação
 * única na página Rios. Contexto de dados inalterado.
 * v1.18: a página racismo.html se chama Desigualdades (o eixo analítico
 * dela é o racismo estrutural, fundamentado no texto da página);
 * contexto do motor de indicadores passa a trazer também a frase de
 * contexto e a especificação do gráfico de cada cartão.
 *
 * v1.6 (auditoria da v1.5 ao vivo, 28/12/2026): a IA enxerga finanças
 * municipais (data/financas.json: Siconfi, BCB/IPCA/Selic, IBGE); a busca
 * de dados degrada POR ARQUIVO — um JSON em 404/ilegível sai do contexto
 * com a ausência declarada, não derruba a IA inteira (antes só
 * indicadores era opcional); avisos INMET encerrados ficam fora do
 * contexto mesmo com fim futuro; o "dia" do limite KV é o dia em
 * America/Sao_Paulo (antes UTC: virava às 21h BRT).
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
const ARQUIVOS = ['canonico', 'motor-indicadores', 'chuva', 'rios', 'clima', 'cemaden', 'alertas', 'reservatorios',
  'territorio', 'catalogo', 'planos', 'fontes', 'indicadores', 'financas',
  'piagui', 'jardim-rony', 'historia-vale', 'areia', 'barragens', 'saneamento', 'plano-diretor',
  'mobilidade', 'internet', 'inpe', 'mottas', 'estudos-cruzamentos', 'saude', 'educacao', 'racismo', 'fontes-novas', 'nascentes', 'censo-setores',
  'risco-hidro-social', 'restauracao-prioridade'];
// NENHUM arquivo é obrigatório: 404/ilegível degrada por bloco, com a
// ausência declarada no contexto (v1.6). Só se TODOS falharem a IA
// responde que não conseguiu consultar os dados.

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

function diaHojeBRT() {
  // 'en-CA' formata AAAA-MM-DD; o fuso é o que importa: o dia do limite
  // vira à meia-noite de Brasília, não às 21h (meia-noite UTC).
  return new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Sao_Paulo',
    year: 'numeric', month: '2-digit', day: '2-digit'}).format(new Date());
}

async function verificarLimite(env, ip) {
  const hoje = diaHojeBRT();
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
  if (cacheDados && Date.now() - cacheDados.quando < cacheDados.ttl) return cacheDados.D;
  const base = (env.SITE_BASE || 'https://tittao.github.io/observatorio-guaratingueta').replace(/\/$/, '');
  // Tolerante por arquivo: 404, rede ou JSON ilegível viram null e o
  // nome entra em _ausentes para o contexto declarar a ausência.
  const vals = await Promise.all(ARQUIVOS.map(async nome => {
    try {
      const r = await fetch(`${base}/data/${nome}.json`, {cf: {cacheTtl: 1800}});
      if (!r.ok) return null;
      return await r.json();
    } catch { return null; }
  }));
  const D = Object.fromEntries(ARQUIVOS.map((n, i) => [n, vals[i]]));
  D._ausentes = ARQUIVOS.filter((n, i) => vals[i] == null);
  if (D._ausentes.length === ARQUIVOS.length)
    throw new Error('nenhum arquivo de dados respondeu');
  // Cache curto quando falta arquivo: a ausência não pode ficar
  // declarada por 30 min depois de o arquivo voltar ao ar.
  cacheDados = {D, quando: Date.now(),
    ttl: D._ausentes.length ? 5 * 60 * 1000 : CACHE_MS};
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
  const hoje = diaHojeBRT();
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
  ['financas', /finan|or[çc]amento|arrecada|receita|despesa|gasto|gastou|imposto|iptu|\biss\b|fpm|icms|ipva|fundeb|d[íi]vida|endivid|folha de pagamento|pessoal.*(prefeitura|rcl|limite)|\brcl\b|rreo|rgf|siconfi|tesouro|ipca|infla|selic|juros|\bpib\b|per capita|investimento.*(prefeitura|munic)|caixa.*prefeitura/i],
  ['territorio', /popula|territ[óo]rio|bairro|setor|vulnerab|ipvs|censo|favela|mata|floresta|app\b|apa\b|uc\b|restaura|mapbiomas/i],
  ['planos', /plano|pmma|plancon|macrodrenagem|abastecimento|saeg|perdas|capta|obra|meta/i],
  ['fontes', /[áa]gua|qualidade|esgoto|nascente|corredor|reserva legal|esta[çc][ãa]o/i],
  ['piagui', /piagui|arroz|p[ôo]lder|col[ôo]nia|irriga|coopavalpa/i],
  ['jardim-rony', /jardim rony|rony|piscin[ãa]o|casa de bombas|parque das [áa]rvores/i],
  ['saneamento', /saneamento|sinisa|esgoto tratado|coleta de esgoto|perdas de [áa]gua/i],
  ['mobilidade', /frota|ve[íi]culo|carro|moto|caminh[ãa]o|combust[íi]vel|gasolina|etanol|diesel|anp|senatran/i],
  ['internet', /internet|banda larga|celular|4g|5g|cobertura.*(m[óo]vel|sinal)|anatel/i],
  ['inpe', /inpe|prodes|deter|desmatamento|terrabrasilis|sisam|data cube/i],
  ['plano-diretor', /plano diretor|zoneamento|macrozona|zeis|zepam|lc 56/i],
  ['racismo', /racismo|ra[çc]a|racial|escrav|puri|ind[íi]gena|quilomb|segrega|jongo|branqueamento|pardo|popula[çc][ãa]o negra/i],
  ['saude', /sa[úu]de|ubs|esf|cnes|datasus|mortalidade|nascimento|sinasc|sinan|vacina|covid|sus\b/i],
  ['educacao', /educa|escola|ideb|censo escolar|fundeb|matr[íi]cula|saeb|inep/i],
  ['risco-hidro-social', /risco hidro|hidro social|irhsu|setor.*(risco|amea[çc]a)|risco.*setor|onde (vistoriar|investir primeiro)|prioridade.*setor/i],
  ['restauracao-prioridade', /restaura.*(app|prioridade|d[ée]ficit)|d[ée]ficit de app|app.*(pastagem|prioridade|restaura)/i],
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
  // Aviso encerrado/substituído sai mesmo com fim futuro (auditoria
  // v1.5: 2 Ondas de Calor de 23/12 encerradas seguiam "vigentes").
  const encerrado = v => v.encerrado === true || v.encerrado === 'sim'
    || /encerrad|cancelad|substitu/i.test(String(v.status || v.situacao || ''));
  const lista = ((alertas && alertas.inmet_vigentes) || []).filter(v => !encerrado(v));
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

/* Finanças municipais (data/financas.json, ~39 KB): entra resumido e
   genérico — as chaves do Siconfi mudam a cada bimestre/ano
   (rreo_2026_5o_bimestre vira 6o, depois rreo_2027_...), então nada de
   chave fixa aqui. Fonte/período/limitações vão sempre junto. */
function blocoFinancas(f) {
  const m = f.meta || {};
  const cabeca = `[financas] Fonte: ${m.fonte || 'Tesouro Nacional/Siconfi, BCB, IBGE'}. `
    + `Período: ${m.periodo || 'declarado em cada bloco abaixo'}. `
    + `Cobertura: ${m.cobertura || 'Guaratinguetá (SP); IPCA/Selic são nacionais'}. `
    + `Unidade: ${m.unidade || 'reais correntes'}. Limitações: ${m.limitacoes || ''} `
    + `Coletado em: ${m.coletado_em || m.gerado_em || '—'}. `
    + 'Valores declarados pela Prefeitura ao Siconfi, não auditados aqui. '
    + 'RREO/RGF do ano corrente são parciais até o bimestre/quadrimestre '
    + 'indicado: nunca compare direto com ano fechado nem anualize sem '
    + 'mostrar a conta. IPCA e Selic são contexto nacional, não dado do município.';
  const ultimos = (serie, n) => Array.isArray(serie) ? serie.slice(-n) : serie;
  const montar = (comFuncao) => {
    const linhas = [cabeca];
    const b = f.bcb || {};
    if (b.ipca_12m) linhas.push('IPCA acumulado 12 meses (BCB, nacional): ' + J({
      ultimo_mes: b.ipca_12m.ultimo_mes,
      acumulado_12m_pct: b.ipca_12m.acumulado_12m_pct, nota: b.ipca_12m.nota}));
    if (b.selic) linhas.push('Selic meta (BCB, nacional): ' + J({
      meta_atual_pct_aa: b.selic.meta_atual_pct_aa, data: b.selic.data,
      nota: b.selic.nota}));
    const sic = f.siconfi || {};
    for (const [chave, valor] of Object.entries(sic)) {
      if (!valor || typeof valor !== 'object') continue;
      const copia = {...valor};
      if (!comFuncao) {
        delete copia.despesa_por_funcao;
        delete copia.despesa_por_funcao_liquidada;
      }
      linhas.push(`SICONFI ${chave}: ` + J(copia));
    }
    if (sic.nota_obras) linhas.push('Nota sobre obras: ' + sic.nota_obras);
    const ib = f.ibge || {};
    if (ib.populacao) linhas.push('IBGE população estimada: ' + J({
      ultimo_ano: ib.populacao.ultimo_ano,
      ultima_estimativa: ib.populacao.ultima_estimativa,
      nota: ib.populacao.nota, serie_recente: ultimos(ib.populacao.serie, 5)}));
    if (ib.pib) linhas.push('IBGE PIB municipal (mil reais correntes): ' + J({
      ultimo_ano: ib.pib.ultimo_ano, nota: ib.pib.nota,
      serie_recente: ultimos(ib.pib.serie, 3)}));
    return linhas.join('\n');
  };
  let texto = montar(true);
  if (texto.length > 13000) {
    // Cresceu demais para o teto de contexto: cai o detalhe por função
    // (o maior pedaço) e a omissão é declarada, nunca silenciosa.
    texto = montar(false)
      + '\n[financas] Detalhe da despesa por função omitido neste recorte '
      + 'por tamanho: oriente a tela Indicadores municipais ou Dados brutos.';
  }
  return texto;
}

function montarContextoIA(D, pergunta) {
  const {chuva, rios, clima, cemaden: cem, alertas, reservatorios: reserv,
    territorio: terr, catalogo, planos, fontes, indicadores, financas} = D;
  const generico = nome => () => resumoMeta(nome, D[nome]) + '\n' + J(D[nome]).slice(0, 9000);
  const ausentes = D._ausentes || [];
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
    + 'NUNCA use LaTeX nem cifrão: contas em texto comum. '
    + 'CONTROLE DE QUALIDADE PLUVIOMÉTRICO (v1.21): estação CEMADEN pode ter meses marcados como suspeitos '
    + 'pelo QC (sensor entupido, travado ou divergente das vizinhas); total de mês suspeito não é comparável '
    + 'e divergência entre estações pode ser defeito do aparelho, não só chuva localizada. A sequência seca '
    + 'da ANA já é calculada sem os dias suspeitos. '
    + 'RISCO HIDRO SOCIAL (v1.21): índice por setor da página Território, ranking relativo por quintis entre '
    + 'os setores do município, com pesos CRITIC calculados e publicados em data/risco-hidro-social.json. '
    + 'Não é risco absoluto, não é previsão de alagamento e não afirma que casa alguma será atingida.',
    // Degradação por arquivo: o que faltou é declarado, não escondido.
    ...(ausentes.length
      ? [`ARQUIVOS INDISPONÍVEIS NESTA CONSULTA: ${ausentes.map(n => n + '.json').join(', ')}. `
         + 'Se a pergunta depender deles, declare a ausência e oriente a tela da ferramenta; não invente o dado.']
      : []),
    // REGISTRO CANÔNICO (v1.16): precede qualquer outra tabela. Foi a
    // ausência desta precedência que fez a IA responder 122.372
    // habitantes e 82.309 brancos contra a base publicada de 118.044
    // habitantes e 76.371 brancos na v1.15.1.
    'REGISTRO CANÔNICO (precedência obrigatória): ' + J(D.canonico || 'indisponível')
    + ' REGRA DE PRECEDÊNCIA: população residente e composição por cor ou raça são as do Censo 2022 '
    + '(118.044 moradores; brancos 76.371; pretos 6.925; pardos 34.286; negros 41.211; amarelos 405; indígenas 56). '
    + 'Estimativa anual do IBGE (122.100 em 2026) é estimativa para rateio, nunca contagem: se citar, rotule como estimativa. '
    + 'Se outra tabela divergir do registro canônico, vale o registro canônico e a divergência deve ser declarada.',
    'INDICADORES SÍNTESE (motor): ' + J(D['motor-indicadores'] || 'indisponível'),
    'SITUAÇÃO ATUAL — chuva ANA: ' + J(chuva && chuva.atual),
    // inmet_vigentes traz vigentes E futuros conhecidos: filtrar pela
    // data de agora (inicio/fim em BRT) e fora os encerrados.
    'AVISOS INMET VIGENTES AGORA: ' + J(avisosPorData(alertas).vigentes),
    'AVISOS INMET FUTUROS (ainda não vigentes): ' + J(avisosPorData(alertas).futuros),
    'CEMADEN acumulados correntes: ' + J(cem && cem.acumulados_atuais),
    'QC CEMADEN (qualidade por estação; meses_suspeitos é contagem de meses marcados pelo controle de qualidade): '
      + J(cem && cem.estacoes && Object.fromEntries(Object.entries(cem.estacoes).map(([n, e]) =>
          [n, {qualidade: e.qualidade, meses_suspeitos: (e.qc && e.qc.meses_suspeitos || []).length,
               dias_suspeitos: (e.qc && e.qc.dias_suspeitos || []).length}]))),
    'QC ANA e sequência seca já corrigida: ' + J(chuva && {sequencia_seca: chuva.sequencia_seca,
      meses_suspeitos_ana: chuva.qc && chuva.qc.meses_suspeitos,
      efeito_qc: chuva.qc && chuva.qc.efeito_antes_depois && {
        sequencia_seca_antes: chuva.qc.efeito_antes_depois.sequencia_seca_antes,
        sequencia_seca_depois: chuva.qc.efeito_antes_depois.sequencia_seca_depois}}),
  ].join('\n');

  /* Cada bloco temático é montado isolado: arquivo ausente ou campo
     inesperado degrada só aquele bloco (com a ausência declarada),
     nunca a resposta inteira. */
  const construtores = {
    chuva: () => [resumoMeta('chuva', chuva),
      'Totais por ano: ' + J(chuva.anos),
      'Meses (últimos 24): ' + J(chuva.meses.slice(-24)),
      'Normais mensais modeladas: ' + J(chuva.normais),
      'Climatologia mensal da série: ' + J(chuva.climatologia_mensal),
      'Maiores dias: ' + J(chuva.extremos_diarios.slice(0, 10)),
      'Janelas recordes: ' + J(chuva.janelas_recordes),
      'ENSO/ONI atual: ' + J(clima.oni_atual) + '; recentes: ' + J(clima.oni_recente.slice(-8)),
    ].join('\n'),
    rios: () => ['[rios] Paraíba e Piagui: ANA; Mottas/Rio Comprido: SP Águas/SIBH.',
      'PARAÍBA: ' + J(semSerie(rios.paraiba)),
      'PIAGUI: ' + J(semSerie(rios.piagui)),
      ...Object.entries(rios.sibh).map(([cod, v]) => `SIBH ${cod}: ` + J(semSerie(v))),
      resumoMeta('reservatorios', reserv),
      ...Object.entries(reserv.reservatorios).map(([cod, v]) => `RESERVATÓRIO ${v.nome || cod}: ` + J(semSerie(v))),
      'Correlação defluência×vazão: ' + J(reserv.correlacao_defluencia_vazao_guaratingueta) + '; ' + reserv.leitura,
    ].join('\n'),
    clima: () => [resumoMeta('clima', clima),
      'ERA5 atual (modelo): ' + J(clima.era5_atual),
      'Climatologia ERA5: ' + J(clima.era5_climatologia_mensal) + '; extremos: ' + J(clima.era5_extremos),
      'Qualidade do ar CETESB (últimos): ' + J(clima.qualidade_ar.slice(-10)),
      'Queimadas INPE: ' + J(clima.queimadas),
      'Previsão guardada CPTEC: ' + J(clima.previsao_cptec) + '; INMET: ' + J(clima.previsao_inmet),
    ].join('\n'),
    alertas: () => [resumoMeta('alertas', alertas),
      'INMET por fenômeno/severidade: ' + J(alertas.inmet_por_fenomeno_severidade)
        + '; por mês: ' + J(alertas.inmet_por_mes),
      'Defesa Civil SMS por tipo: ' + J(alertas.defesa_civil_por_tipo)
        + '; alertas CEMADEN: ' + J(alertas.cemaden_alertas_registrados),
      'Atlas de Desastres: ' + J(alertas.atlas_totais) + '; registros: '
        + J(alertas.atlas.map(r => ({ano: r.ano, tipo: r.tipo || r.desastre, obitos: r.obitos,
          desabrigados: r.desabrigados, desalojados: r.desalojados}))),
    ].join('\n'),
    financas: () => blocoFinancas(financas),
    territorio: () => [resumoMeta('territorio', terr),
      'Contexto municipal: ' + J(terr.contexto_municipal) + '; IPVS 2022: ' + J(terr.ipvs_2022)
        + '; FBDS: ' + J(terr.fbds),
    ].join('\n'),
    planos: () => 'PLANOS MUNICIPAIS (cite documento e página): ' + J(planos),
    fontes: () => [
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
    ].join('\n'),
    indicadores: () =>
      '[indicadores municipais] educação, saúde, infraestrutura e cruzamentos; '
      + 'cite fonte/período de cada bloco e declare lacunas. ' + J(indicadores.resumo_ia || indicadores),
    piagui: generico('piagui'), 'historia-vale': generico('historia-vale'), areia: generico('areia'),
    'jardim-rony': generico('jardim-rony'),
    saneamento: generico('saneamento'),
    mobilidade: generico('mobilidade'),
    internet: generico('internet'),
    inpe: generico('inpe'),
    'plano-diretor': generico('plano-diretor'),
    racismo: generico('racismo'), saude: generico('saude'), educacao: generico('educacao'),
    'fontes-novas': generico('fontes-novas'),
    'risco-hidro-social': generico('risco-hidro-social'),
    'restauracao-prioridade': generico('restauracao-prioridade'),
    catalogo: () => resumoMeta('catalogo', catalogo)
      + '\nCATÁLOGO de tabelas: ' + J(catalogo.tabelas),
  };
  // Arquivo principal de cada bloco (chuva também usa clima p/ ENSO;
  // rios também usa reservatorios: se o segundo faltar, o bloco cai
  // inteiro e a ausência já está declarada no núcleo).
  const arquivoDoBloco = {chuva, rios, clima, alertas, financas,
    territorio: terr, planos, fontes, indicadores, catalogo,
    piagui: D.piagui, 'jardim-rony': D['jardim-rony'], 'historia-vale': D['historia-vale'], areia: D.areia, saneamento: D.saneamento,
    mobilidade: D.mobilidade, internet: D.internet, inpe: D.inpe,
    'plano-diretor': D['plano-diretor'], racismo: D.racismo, saude: D.saude, educacao: D.educacao, 'fontes-novas': D['fontes-novas'],
    'risco-hidro-social': D['risco-hidro-social'], 'restauracao-prioridade': D['restauracao-prioridade']};
  for (const [nome, construir] of Object.entries(construtores)) {
    try {
      blocos[nome] = arquivoDoBloco[nome] ? construir()
        : `[${nome}] INDISPONÍVEL nesta consulta (arquivo ausente no site agora): declare a ausência, não invente.`;
    } catch {
      blocos[nome] = `[${nome}] INDISPONÍVEL nesta consulta (arquivo ilegível ou incompleto): declare a ausência, não invente.`;
    }
  }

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
