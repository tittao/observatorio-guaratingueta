/**
 * Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá.
 * Site estático sem build. Dados em data/*.json gerados por scripts/gerar_snapshots.py
 * a partir do banco de clima local. Chuva oficial: ANA/CEMADEN. ERA5/Open-Meteo: modelo.
 */
'use strict';
const $ = s => document.querySelector(s);
const MESES = ['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];
const MESES_L = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'];
const nf = (v, dec = 1) => v === null || v === undefined || Number.isNaN(v) ? '—'
  : Number(v).toLocaleString('pt-BR', {minimumFractionDigits: dec, maximumFractionDigits: dec});
const ni = v => v === null || v === undefined ? '—' : Number(v).toLocaleString('pt-BR');
const dataBR = iso => { if (!iso) return '—'; const [a, m, d] = String(iso).slice(0, 10).split('-'); return `${d}/${m}/${a}`; };
const dataHoraBR = v => { if (!v) return '—'; const t = String(v).replace('T', ' ');
  const [d, h] = t.split(' '); return dataBR(d) + (h ? ' ' + h.slice(0, 5) : ''); };
const COND_CPTEC = {c:['bi-cloud-rain','Chuva'], pn:['bi-cloud-sun','Parcialmente nublado'], pc:['bi-cloud-sun','Parcialmente nublado'],
  n:['bi-clouds','Nublado'], cl:['bi-sun','Céu claro'], e:['bi-clouds','Encoberto'], ci:['bi-cloud-rain','Chuvas isoladas'],
  cv:['bi-cloud-drizzle','Chuvisco'], t:['bi-cloud-lightning-rain','Tempestade'], ps:['bi-sun','Predomínio de sol'],
  cm:['bi-cloud-rain','Chuva pela manhã'], cn:['bi-cloud-rain','Chuva à noite'], pt:['bi-cloud-rain','Pancadas à tarde'],
  pm:['bi-cloud-rain','Pancadas pela manhã'], np:['bi-cloud-rain','Nublado com pancadas'], g:['bi-cloud-snow','Geada'],
  ne:['bi-cloud-snow','Neve'], nd:['bi-cloud','Não definido']};
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function buscarJSON(caminho) {
  const r = await fetch(caminho);
  if (r.ok) return r.json();
  // Arquivos grandes podem estar partidos em .part1, .part2, ... no repositório.
  let texto = '';
  for (let i = 1; ; i++) {
    const p = await fetch(`${caminho}.part${i}`);
    if (!p.ok) break;
    texto += await p.text();
  }
  if (!texto) throw new Error(`${caminho}: HTTP ${r.status}`);
  return JSON.parse(texto);
}
const cache = {};
async function dados(nome) { if (!cache[nome]) cache[nome] = await buscarJSON(`data/${nome}.json`); return cache[nome]; }
function fonte(meta) {
  if (!meta) return '';
  return `<div class="fonte">Fonte: ${esc(meta.fonte)}. Período: ${esc(meta.periodo)}. Cobertura: ${esc(meta.cobertura)}. ${esc(meta.ressalvas || '')}</div>`;
}
function card(rotulo, valor, leitura, meta, link) {
  return `<div class="col"><div class="card-obs"><div class="rotulo">${esc(rotulo)}</div>
    <div class="valor">${valor}</div><div class="leitura">${leitura}</div>${fonte(meta)}
    ${link ? `<div class="mt-2"><a href="${link}">Detalhe →</a></div>` : ''}</div></div>`;
}
function cardGrafico(id, rotulo, leitura, meta, link, altura = 'grafico') {
  return `<div class="col"><div class="card-obs"><div class="rotulo">${esc(rotulo)}</div>
    <div class="${altura}"><canvas id="${id}"></canvas></div><div class="leitura">${leitura}</div>${fonte(meta)}
    ${link ? `<div class="mt-2"><a href="${link}">Detalhe →</a></div>` : ''}</div></div>`;
}
const CORES = {azul: '#14607a', azulClaro: '#5b9bb5', verde: '#1e7a34', ambar: '#d9930d', vermelho: '#b3261e', cinza: '#8aa0ab', roxo: '#6a4c93'};
function grafico(id, tipo, rotulos, conjuntos, opcoes = {}) {
  const el = document.getElementById(id); if (!el || typeof Chart === 'undefined') return;
  new Chart(el, {type: tipo, data: {labels: rotulos, datasets: conjuntos},
    options: {responsive: true, maintainAspectRatio: false, interaction: {mode: 'index', intersect: false},
      plugins: {legend: {display: conjuntos.length > 1, labels: {boxWidth: 12, font: {size: 11}}}},
      scales: {x: {ticks: {maxTicksLimit: opcoes.maxTicks || 12, font: {size: 10}}},
               y: {title: {display: !!opcoes.unidade, text: opcoes.unidade || ''}, ticks: {font: {size: 10}},
                   ...(opcoes.yMin !== undefined ? {min: opcoes.yMin} : {}), ...(opcoes.yMax !== undefined ? {max: opcoes.yMax} : {})}}}});
}
const linha = (rotulo, dadosArr, cor, extra = {}) => ({label: rotulo, data: dadosArr, borderColor: cor,
  backgroundColor: cor + '33', borderWidth: 1.8, pointRadius: 0, tension: .25, spanGaps: false, ...extra});
const barra = (rotulo, dadosArr, cor, extra = {}) => ({label: rotulo, data: dadosArr, backgroundColor: cor, borderWidth: 0, ...extra});
function tabela(cabecalho, linhas) {
  return `<div class="table-responsive"><table class="table table-sm tabela"><thead><tr>${cabecalho.map(h => `<th>${esc(h)}</th>`).join('')}</tr></thead>
    <tbody>${linhas.map(l => `<tr>${l.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function estagioChuva(pctNormal) {
  if (pctNormal === null || pctNormal === undefined) return ['Sem referência', 'est-atencao'];
  if (pctNormal < 70) return ['Abaixo do normal', 'est-atencao'];
  if (pctNormal <= 130) return ['Dentro do normal', 'est-normal'];
  if (pctNormal <= 180) return ['Acima do normal', 'est-alerta'];
  return ['Muito acima do normal', 'est-critico'];
}
function estagioPercentil(p) {
  if (p === null || p === undefined) return ['Sem referência', 'est-atencao'];
  if (p < 75) return ['Normal', 'est-normal'];
  if (p < 90) return ['Atenção', 'est-atencao'];
  if (p < 97) return ['Alerta', 'est-alerta'];
  return ['Crítico', 'est-critico'];
}
const badge = ([txt, cls]) => `<span class="badge-estagio ${cls}">${esc(txt)}</span>`;
/* Seções e blocos com ícone — usados nos relatórios e nas páginas temáticas. */
const secaoRel = (icone, titulo, conteudo) =>
  `<h3 class="rel-secao"><i class="bi ${icone}"></i> ${esc(titulo)}</h3>${conteudo}`;
const blocoRel = (icone, titulo, texto, cls = 'rel-bloco') =>
  `<div class="${cls}"><div class="fw-semibold"><i class="bi ${icone}"></i> ${esc(titulo)}</div><div>${texto}</div></div>`;
const sevBadge = sev => { const cor = {'Perigo Potencial': '#b8860b', 'Perigo': '#d35400', 'Grande Perigo': '#b3261e'}[sev] || '#5b6f7a';
  const ic = sev === 'Grande Perigo' ? 'bi-exclamation-octagon-fill' : sev === 'Perigo' ? 'bi-exclamation-triangle-fill' : 'bi-exclamation-circle-fill';
  return `<span class="badge-estagio" style="background:${cor}"><i class="bi ${ic}"></i> ${esc(sev)}</span>`; };
const iconeAlerta = desc => /calor/i.test(desc) ? 'bi-thermometer-sun' : /tempestade/i.test(desc) ? 'bi-cloud-lightning-rain'
  : /chuva|acumulado/i.test(desc) ? 'bi-cloud-rain-heavy' : /vento|vendaval/i.test(desc) ? 'bi-wind' : 'bi-exclamation-triangle';
/* Selo de risco 0–3, mesmos limiares e cores dos semáforos da página Hoje. */
const RISCO_SELO = [['Sem risco', '#1e7a34', 'bi-check-circle-fill'], ['Atenção', '#b8860b', 'bi-exclamation-circle-fill'],
  ['Risco', '#d35400', 'bi-exclamation-triangle-fill'], ['Risco alto', '#b3261e', 'bi-exclamation-octagon-fill']];
const seloRisco = (nivel, frase) => { const [nome, cor, ic] = RISCO_SELO[Math.max(0, Math.min(3, nivel))];
  return `<span class="badge-estagio" style="background:${cor}"><i class="bi ${ic}"></i> ${nome}</span> <span class="small">${esc(frase)}</span>`; };



/* ================= PLANOS MUNICIPAIS ================= */
function blocoTamandare(planos, rios, cem, chuva) {
  const t = planos.tamandare, mot = rios.sibh['2D-067'];
  const maiorCem = cem.acumulados_atuais.slice().sort((x, y) => (y.acc_96h || 0) - (x.acc_96h || 0))[0];
  return `<div class="card-obs mb-3" style="border-top:5px solid #b3261e">
    <div class="rotulo"><i class="bi bi-house-exclamation"></i> Jardim Tamandaré hoje — bairro que inunda pelo Ribeirão dos Motas</div>
    <p class="leitura">${esc(t.mecanismo)} ${esc(t.historico)}</p>
    <div class="row g-3">
      <div class="col-md-4"><div class="border rounded p-3 h-100">
        <div class="fw-semibold"><i class="bi bi-water"></i> Barragem dos Mottas agora</div>
        <div class="valor">${nf(mot.atual.valor_convertido, 2)} m</div>
        <div class="leitura">Cota altimétrica SIBH em ${dataBR(mot.atual.data)}, máxima do dia ${nf(mot.atual.max_convertido, 2)} m,
        a ${nf(mot.distancia_extravasamento_m, 2)} m do extravasamento (582,14 m). Percentil ${nf(mot.percentil_atual, 0)} da série desde mai/2025.</div></div></div>
      <div class="col-md-4"><div class="border rounded p-3 h-100">
        <div class="fw-semibold"><i class="bi bi-cloud-rain-heavy"></i> Chuva recente</div>
        <div class="leitura">ANA: ${nf(chuva.atual.acumulados['7d'].total_mm)} mm em 7 dias e ${nf(chuva.atual.acumulados['30d'].total_mm)} mm em 30 dias.
        Maior pluviômetro CEMADEN em 96 h: ${esc(maiorCem.nome_estacao)}, ${nf(maiorCem.acc_96h)} mm.
        Solo já molhado faz a água nova escoar mais rápido para o ribeirão.</div></div></div>
      <div class="col-md-4"><div class="border rounded p-3 h-100">
        <div class="fw-semibold"><i class="bi bi-signpost-split"></i> Se a água subir</div>
        <div class="leitura">Ponto de encontro: ${esc(t.ponto_encontro.local)}. Abrigo: ${esc(t.abrigo.local)}.
        ${esc(t.tempo_resposta)} Emergência: <strong>199</strong> (Defesa Civil) e <strong>193</strong> (Bombeiros).</div></div></div>
    </div>
    ${secaoRel('bi-list-check', 'Níveis oficiais do plano de contingência',
      tabela(['Estado', 'Critério (régua local da barragem)'],
        t.limiares.map(l => [`<strong>${esc(l.estado)}</strong>`, esc(l.criterio)])))}
    <div class="alert alert-warning mb-2"><i class="bi bi-exclamation-triangle"></i> <strong>Por que não dizemos o estado atual:</strong>
    ${esc(t.ressalva_regua)}</div>
    ${tabela(['Trecho mapeado', 'Classe', 'Residências', 'Rotas de fuga'],
      t.trechos.map(x => [`<strong>${esc(x.local)}</strong> (p.${x.pagina})`, esc(x.classe), esc(x.residencias), esc(x.rotas.join('; '))]))}
    <div class="fonte">Fonte: ${esc(t.documento)}; cota SP Águas/SIBH 2D-067; chuva ANA 58204000 e CEMADEN. Trechos também na camada
    “PLANCON Tamandaré” dos <a href="mapas.html">Mapas Temáticos</a> (geocodificação por rua, não shapefile oficial).</div></div>`;
}
function blocoQueimadas(planos, clima) {
  const e = planos.estiagem, oc = e.ocorrencias_2025;
  const focos = clima.queimadas || [];
  const anos = {};
  for (const f of focos) { const ano = String(f.data_hora_gmt).slice(0, 4); anos[ano] = (anos[ano] || 0) + 1; }
  return `<div class="card-obs mb-3" style="border-top:5px solid #d35400">
    <div class="rotulo"><i class="bi bi-fire"></i> Queimadas — onde o fogo aparece e quando o plano de estiagem aciona</div>
    <p class="leitura">Na estiagem, o risco principal é fogo em mato e terreno. O plano municipal aciona por umidade do ar:
    quanto mais seco o ar, maior o estado de atenção. Em 2025 foram <strong>${oc.total} ocorrências</strong> atendidas,
    ${oc.por_tipo[0][1]} delas fogo em vegetação, com ${oc.tempo_total_combate_h} horas de combate no ano (${esc(e.documento)}, p.${oc.pagina}).</p>
    <div class="row g-3">
      <div class="col-lg-6">${secaoRel('bi-geo-alt', 'Bairros com mais ocorrências em 2025',
        tabela(['Bairro', 'Ocorrências'], oc.bairros.map(b => [esc(b[0]), b[1]])))}</div>
      <div class="col-lg-6">${secaoRel('bi-droplet-half', 'Gatilho oficial — umidade relativa do ar',
        tabela(['Estado', 'Critério'], e.gatilho.map(g => [`<strong>${esc(g.estado)}</strong>`, esc(g.criterio)])))}
        <div class="leitura">Focos de satélite INPE nesta ferramenta: ${Object.entries(anos).map(([ano, n]) => `${ano}: ${n}`).join(' · ') || 'sem registro'}.
        ${esc(e.nota_satelite)}</div></div>
    </div>
    <div class="fonte">Fonte: ${esc(e.documento)}; focos INPE/BDQueimadas no banco de clima. Sem série local pública de umidade,
    o gatilho é mostrado como regra do plano, não como estado atual calculado.</div></div>`;
}
function blocoPMMA(planos, terr) {
  const p = planos.pmma;
  const floresta = terr.mapbiomas['3'], urbana = terr.mapbiomas['24'];
  return `<h2>Plano Municipal de Mata Atlântica (PMMA)</h2>
    <div class="card-obs mb-3" style="border-top:5px solid #1e7a34">
    <div class="rotulo"><i class="bi bi-tree"></i> O que o plano promete — e o que falta nele</div>
    <p class="leitura">O PMMA, aprovado em 18/09/2024, é o plano da mata do município. ${esc(p.sem_meta)}</p>
    <div class="alert alert-warning"><i class="bi bi-flag"></i> <strong>Achado de governança:</strong> sem meta numérica e sem linha de base única,
    qualquer número de “progresso” pode ser escolhido depois. O papel desta ferramenta é mostrar as fontes lado a lado, como abaixo.</div>
    ${secaoRel('bi-bar-chart', 'Quanta mata Guaratinguetá tem? Depende da fonte',
      tabela(['Fonte citada no PMMA', 'Área', 'Participação', 'Página'],
        p.cobertura_fontes.map(f => [esc(f.fonte), `${ni(f.ha)} ha`, esc(f.pct), f.pagina])))}
    <div class="leitura">Na série MapBiomas desta ferramenta, a floresta foi de ${ni(floresta.serie[0][1])} ha em ${floresta.serie[0][0]}
    para ${ni(floresta.serie.at(-1)[1])} ha em ${floresta.serie.at(-1)[0]}, enquanto a área urbana foi de ${ni(urbana.serie[0][1])} ha
    para ${ni(urbana.serie.at(-1)[1])} ha. É evolução comparável ano a ano, mas não substitui a linha de base oficial que o plano não escolheu.</div>
    ${secaoRel('bi-water', 'Áreas de Preservação Permanente — quanto tem mata',
      tabela(['Tipo de APP', 'Área', 'Com mata'], p.app.map(x => [esc(x.tipo), `${ni(x.ha)} ha`, `${x.pct_com_mata}%`])) +
      `<div class="leitura">${esc(p.passivo)} (PMMA, p.${p.app_pagina}). Categorias podem se sobrepor; não somar.</div>`)}
    ${secaoRel('bi-signpost-2', 'Áreas prioritárias do plano',
      tabela(['Área', 'Prioridade', 'Área (ha)'], p.areas_prioritarias.map(x => [esc(x[0]), esc(x[1]), ni(x[2])])) +
      `<div class="leitura">Quadro do grupo de trabalho do PMMA (p.${p.areas_pagina}). Sem shapefile público acompanhando o plano,
      estas áreas ainda não viram camada no mapa.</div>`)}
    <div class="leitura">Links citados e verificados: ${p.links.map(l => `<a href="${esc(l[1])}" target="_blank" rel="noopener">${esc(l[0])}</a>`).join(' · ')}.</div>
    <div class="fonte">Fonte: ${esc(p.documento)}; evolução MapBiomas Coleção 11 nesta ferramenta.</div></div>`;
}
function blocoAbastecimento(planos, chuva, rios) {
  const ab = planos.abastecimento, mot = rios.sibh['2D-067'];
  const usoDia = ab.captacoes.reduce((s, c) => s + (c.uso_medio_2023_m3h || 0) * 24, 0);
  const horas = usoDia ? ab.reservacao_m3 / (usoDia / 24) : null;
  return `<h2>Abastecimento de água</h2>
    <div class="card-obs mb-3" style="border-top:5px solid #14607a">
    <div class="rotulo"><i class="bi bi-droplet"></i> De onde vem a água da cidade</div>
    <p class="leitura">Guaratinguetá bebe principalmente do Ribeirão Guaratinguetá, com reforço do Ribeirão dos Lemes e de poços.
    É por serem captação que esses ribeirões não têm estação pública de medição nesta ferramenta. Cobertura declarada:
    ${nf(ab.cobertura_pct, 2)}% da população (2023).</p>
    ${tabela(['Captação', 'Outorga (m³/h)', 'Uso médio 2023 (m³/h)', 'Uso da outorga', 'Nota'],
      ab.captacoes.map(c => [`<strong>${esc(c.manancial)}</strong> (p.${c.pagina})`, nf(c.outorga_m3h, c.outorga_m3h < 10 ? 1 : 0),
        c.uso_medio_2023_m3h ? ni(c.uso_medio_2023_m3h) : '—',
        c.uso_medio_2023_m3h ? nf(100 * c.uso_medio_2023_m3h / c.outorga_m3h, 0) + '%' : '—', esc(c.nota)]))}
    <div class="row g-3">
      <div class="col-md-4"><div class="border rounded p-3 h-100"><div class="fw-semibold"><i class="bi bi-database"></i> Reservação</div>
        <div class="valor">${ni(ab.reservacao_m3)} m³</div>
        <div class="leitura">Equivale a cerca de ${horas ? nf(horas, 0) : '—'} horas do consumo médio captado em 2023 nas duas captações principais
        (conta desta ferramenta: reservação dividida pela vazão média captada). ${esc(ab.pocos)}</div></div></div>
      <div class="col-md-4"><div class="border rounded p-3 h-100"><div class="fw-semibold"><i class="bi bi-graph-down-arrow"></i> Perdas de água</div>
        <div class="valor">${nf(ab.perdas.atual_pct, 2)}%</div>
        <div class="leitura">Metas do plano: ${ab.perdas.metas.map(m => `${m[1]}% até ${m[0]}`).join(', ')}.
        ${esc(ab.perdas.divergencia)}</div></div></div>
      <div class="col-md-4"><div class="border rounded p-3 h-100"><div class="fw-semibold"><i class="bi bi-cloud-rain"></i> Chuva e estiagem hoje</div>
        <div class="leitura">Chuva ANA: ${nf(chuva.atual.acumulados['30d'].total_mm)} mm em 30 dias e ${nf(chuva.atual.acumulados['90d'].total_mm)} mm em 90 dias.
        Cota dos Mottas: ${nf(mot.atual.valor_convertido, 2)} m. ${esc(ab.nota_estiagem)}</div></div></div>
    </div>
    <div class="leitura">${esc(ab.investimento)}</div>
    <div class="fonte">Fonte: ${esc(ab.documento)}; chuva ANA 58204000; cota SP Águas/SIBH 2D-067.</div></div>`;
}
function blocoMacrodrenagem(planos) {
  const m = planos.macrodrenagem; if (!m) return '';
  const bacias = m.bacias || [], pontos = m.pontos_criticos || [], obras = m.obras || [];
  return `<h2>Plano Diretor de Macrodrenagem</h2>
    <div class="card-obs mb-3" style="border-top:5px solid #6a4c93">
    <div class="rotulo"><i class="bi bi-diagram-3"></i> Como a água da chuva deveria escoar — e onde ela trava</div>
    <p class="leitura">${esc(m.resumo || '')}</p>
    ${m.criterios ? `<div class="leitura"><strong>Critérios de projeto:</strong> ${esc(m.criterios)}</div>` : ''}
    ${bacias.length ? secaoRel('bi-water', `As ${bacias.length} bacias estudadas`,
      tabela(['Bacia', 'Área', 'Curso principal', 'Observação'],
        bacias.map(b => [`<strong>${esc(b.nome)}</strong>${b.pagina ? ` (p.${b.pagina})` : ''}`,
          b.area_km2 ? `${nf(b.area_km2, 1)} km²` : (b.area_ha ? `${ni(b.area_ha)} ha` : '—'),
          esc(b.curso_principal || '—'), esc(b.observacao || '—')]))) : ''}
    ${pontos.length ? secaoRel('bi-exclamation-triangle', 'Pontos críticos de alagamento apontados pelo plano',
      tabela(['Local', 'Bacia/córrego', 'Problema', 'Página'],
        pontos.map(x => [`<strong>${esc(x.local)}</strong>`, esc(x.bacia || '—'), esc(x.problema || x.causa || '—'), x.pagina || '—']))) : ''}
    ${obras.length ? secaoRel('bi-cone-striped', 'Obras e intervenções propostas',
      tabela(['Intervenção', 'Local/bacia', 'Custo estimado', 'Prazo/prioridade'],
        obras.map(o => [`<strong>${esc(o.nome || o.tipo)}</strong>${o.pagina ? ` (p.${o.pagina})` : ''}`, esc(o.local || o.bacia || '—'),
          o.custo_reais ? 'R$ ' + ni(Math.round(o.custo_reais)) : esc(o.custo || '—'), esc(o.prazo || o.prioridade || '—')]))) : ''}
    ${m.total_obras ? `<div class="leitura"><strong>Total estimado das intervenções:</strong> ${esc(m.total_obras)}</div>` : ''}
    ${m.tamandare ? `<div class="alert alert-info"><i class="bi bi-house-exclamation"></i> <strong>Cruzamento com o Tamandaré:</strong> ${esc(m.tamandare)}</div>` : ''}
    ${m.comparacao ? `<div class="leitura">${esc(m.comparacao)}</div>` : ''}
    <div class="fonte">Fonte: ${esc(m.documento || 'Plano Diretor de Macrodrenagem, Relatório Técnico R09, dez/2024')}.</div></div>`;
}

/* ================= HOJE ================= */
async function paginaHoje() {
  const [chuva, rios, reserv, alertas, clima, cem, planos] = await Promise.all(
    ['chuva', 'rios', 'reservatorios', 'alertas', 'clima', 'cemaden', 'planos'].map(dados));
  const a = chuva.atual, par = rios.paraiba, mot = rios.sibh['2D-067'];
  const vig = alertas.inmet_vigentes;
  const maisGrave = vig.find(v => v.severidade === 'Grande Perigo') || vig.find(v => v.severidade === 'Perigo') || vig[0];
  $('#conteudo').innerHTML = `
    <h1>Guaratinguetá hoje</h1>
    <p class="subtitulo">Situação medida nas estações do município e da bacia, comparada com a série histórica e com a normal climatológica.
    Último dia fechado de chuva e rio: <strong>${dataBR(a.data)}</strong>. Previsão e temperatura de modelo vão rotuladas como modelo.</p>
    <div id="previsao-topo"><div class="card-obs"><div class="rotulo">Previsão do tempo — hoje e próximos 7 dias</div><p class="text-muted mb-0">Buscando previsão…</p></div></div>
    <div id="leitura-cruzada"></div>
    ${vig.length ? `<div class="alert ${maisGrave.severidade === 'Grande Perigo' ? 'alert-danger' : maisGrave.severidade === 'Perigo' ? 'alert-warning' : 'alert-info'}">
      <strong>${vig.length} aviso(s) do INMET vigente(s)</strong> para Guaratinguetá. Mais grave: ${esc(maisGrave.descricao)} — ${esc(maisGrave.severidade)},
      de ${esc(String(maisGrave.inicio).slice(0, 16).replace('T', ' '))} a ${esc(String(maisGrave.fim).slice(0, 16).replace('T', ' '))}.
      <a href="alertas.html">Ver todos</a></div>` : '<div class="alert alert-success">Nenhum aviso do INMET vigente para Guaratinguetá no snapshot.</div>'}
    <div class="row row-cols-1 row-cols-md-2 row-cols-xl-4 g-3">
      ${card('Chuva acumulada — mês', `${nf(a.mes.total_mm)} mm`,
        `${nf(a.mes.pct_normal, 0)}% da normal de ${MESES_L[a.mes.mes - 1]} (${nf(a.mes.normal_mm, 0)} mm) em ${a.mes.dias_com_leitura} dias com leitura. ${badge(estagioChuva(a.mes.pct_normal))}`,
        chuva.meta, 'chuva.html')}
      ${card('Chuva acumulada — ano', `${nf(a.ano.total_mm)} mm`,
        `${nf(a.pct_normal_anual, 0)}% da normal anual modelada; ${a.ano.dias_25mm} dias ≥ 25 mm e ${a.ano.dias_50mm} dias ≥ 50 mm no ano.`,
        chuva.meta, 'chuva.html')}
      ${card('Rio Paraíba do Sul — vazão', `${nf(par.atual.vazao_media, 0)} m³/s`,
        `Nível médio ${nf(par.atual.nivel_medio / 100, 2)} m em ${dataBR(par.atual.data)}; percentil ${nf(par.vazao_percentil_geral, 0)} da série desde 2018 e ${nf(par.vazao_percentil_mes, 0)} para o mês. ${badge(estagioPercentil(par.vazao_percentil_geral))}`,
        par.meta, 'rios.html')}
      ${card('Barragem dos Mottas — cota', `${nf(mot.atual.valor_convertido, 2)} m`,
        `Máxima do dia ${nf(mot.atual.max_convertido, 2)} m, a ${nf(mot.distancia_extravasamento_m, 2)} m do extravasamento (582,14 m). Percentil ${nf(mot.percentil_atual, 0)} desde mai/2025.`,
        mot.meta, 'rios.html')}
    </div>
    ${blocoTamandare(planos, rios, cem, chuva)}
    <h2>Acumulados e previsão</h2>
    <div class="row row-cols-1 row-cols-lg-2 g-3">
      <div class="col"><div class="card-obs"><div class="rotulo">Chuva ANA por janela (mm)</div>
        ${[1, 3, 7, 15, 30, 60, 90].map(n => `<div class="kpi-linha"><span>Últimos ${n} dia(s)</span><strong>${nf(a.acumulados[n + 'd'].total_mm)} mm</strong><span class="text-muted">${a.acumulados[n + 'd'].dias_com_leitura}/${n} dias com leitura</span></div>`).join('')}
        ${fonte(chuva.meta)}</div></div>
      <div class="col"><div class="card-obs"><div class="rotulo">Pluviômetros CEMADEN — acumulados correntes (mm)</div>
        ${tabela(['Estação', '12 h', '24 h', '48 h', '72 h', '96 h'],
          cem.acumulados_atuais.map(e => [esc(e.nome_estacao), nf(e.acc_12h), nf(e.acc_24h), nf(e.acc_48h), nf(e.acc_72h), nf(e.acc_96h)]))}
        <div class="leitura">Divergência entre estações no mesmo período indica chuva localizada; a decisão de campo deve olhar a estação do bairro, não a média.</div>
        ${fonte(cem.meta)}</div></div>
      <div class="col"><div class="card-obs"><div class="rotulo">Previsão guardada — CPTEC/INPE e INMET</div>
        ${tabela(['Data', 'CPTEC condição', 'Mín–Máx CPTEC', 'INMET (tarde)'],
          clima.previsao_cptec.map(p => { const i = clima.previsao_inmet.find(x => x.data_prevista === p.data_previsao && x.periodo === 'tarde');
            return [dataBR(p.data_previsao), esc(p.condicao), `${nf(p.minima, 0)}–${nf(p.maxima, 0)} °C`, i ? esc(i.resumo) : '—']; }))}
        ${fonte(clima.meta)}</div></div>
      <div class="col"><div class="card-obs"><div class="rotulo">Reservatórios de montante — volume útil e defluência</div>
        ${tabela(['Reservatório', 'Volume útil', 'Defluência', 'Vertida'],
          ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'].map(n => { const r = reserv.reservatorios[n].atual;
            return [esc(reserv.reservatorios[n].nome), `${nf(r.volume_util_pct)}%`, `${nf(r.vazao_defluente, 0)} m³/s`, `${nf(r.vazao_vertida, 0)} m³/s`]; }))}
        <div class="leitura">${esc(reserv.leitura)}</div>${fonte(reserv.meta)}</div></div>
    </div>
    <h2>Temperatura (modelo ERA5) e qualidade do ar</h2>
    <div class="row row-cols-1 row-cols-md-3 g-3">
      ${card('Temperatura máxima — último dia ERA5', `${nf(clima.era5_atual.temp_max)} °C`,
        `${dataBR(clima.era5_atual.data)}; mínima ${nf(clima.era5_atual.temp_min)} °C, umidade média ${nf(clima.era5_atual.umidade_media, 0)}%, vento máximo ${nf(clima.era5_atual.vento_max_kmh, 0)} km/h. Modelo, não estação.`,
        clima.meta, 'cronograma.html')}
      ${card('Qualidade do ar — CETESB', clima.qualidade_ar.length ? `${ni(clima.qualidade_ar.at(-1).indice)} (${esc(clima.qualidade_ar.at(-1).poluente)})` : '—',
        clima.qualidade_ar.length ? `Boletim de ${esc(clima.qualidade_ar.at(-1).data_hora)}; índice até 40 é classificado como bom pela CETESB. Série guardada ainda curta (coleta iniciada em dez/2026).` : 'Sem boletim guardado.',
        clima.meta, 'dashboard.html')}
      ${card('ENSO — Oceanic Niño Index', nf(clima.oni_atual.oni, 2),
        `Temporada ${esc(clima.oni_atual.temporada)}/${clima.oni_atual.ano}: ${esc(clima.oni_atual.fase)}. Contexto climático de fundo, não previsão local.`,
        clima.meta, 'chuva.html')}
    </div>`;
  carregarPrevisaoTopo(clima, {chuva, cem, alertas, rios});
}

/* ================= DASHBOARD ================= */
async function paginaDashboard() {
  const [chuva, rios, reserv, alertas, clima, terr] = await Promise.all(
    ['chuva', 'rios', 'reservatorios', 'alertas', 'clima', 'territorio'].map(dados));
  const a = chuva.atual, par = rios.paraiba, mot = rios.sibh['2D-067'];
  const mesesAno = chuva.meses.filter(m => m.ano === a.ano.ano);
  const ipvsAlta = terr.ipvs_2022.filter(g => g.grupo.includes('Alta')).reduce((s, g) => s + g.n_pessoas, 0);
  const ipvsTotal = terr.ipvs_2022.reduce((s, g) => s + g.n_pessoas, 0);
  const urbana = terr.mapbiomas['24'].serie;
  $('#conteudo').innerHTML = `
    <h1>Dashboard</h1>
    <p class="subtitulo">Blocos independentes, um indicador por bloco, sempre com referência histórica ou normal, fonte, período e cobertura.
    Clique em Detalhe para a série completa. Último dia fechado: <strong>${dataBR(a.data)}</strong>.</p>
    <div class="row row-cols-1 row-cols-md-2 row-cols-xl-4 g-3">
      ${cardGrafico('g-mes-normal', 'Chuva do mês × normal',
        `${MESES_L[a.mes.mes - 1]}: ${nf(a.mes.total_mm)} mm de ${nf(a.mes.normal_mm, 0)} mm normais (${nf(a.mes.pct_normal, 0)}%).`,
        chuva.meta, 'chuva.html')}
      ${cardGrafico('g-acum-anos', 'Acumulado do ano até a data, por ano',
        `${a.ano.ano} soma ${nf(a.ano.total_mm)} mm até ${dataBR(a.data).slice(0, 5)}; 2021/2022 incompletos não entram na comparação de recorde.`,
        chuva.meta, 'chuva.html')}
      ${cardGrafico('g-paraiba', 'Vazão do Paraíba — últimos 180 dias',
        `Atual ${nf(par.atual.vazao_media, 0)} m³/s, percentil ${nf(par.vazao_percentil_geral, 0)} da série 2018–2026 (mediana ${nf(par.vazao_m3s.mediana, 0)}, p90 ${nf(par.vazao_m3s.p90, 0)} m³/s).`,
        par.meta, 'rios.html')}
      ${cardGrafico('g-mottas', 'Cota da Barragem dos Mottas — 180 dias',
        `Atual ${nf(mot.atual.valor_convertido, 2)} m; extravasamento em 582,14 m.`,
        mot.meta, 'rios.html')}
      ${cardGrafico('g-reserv', 'Volume útil dos reservatórios (%)',
        'Paraibuna, Santa Branca e Jaguari são montante; Funil é jusante e não alimenta Guaratinguetá.',
        reserv.meta, 'rios.html')}
      ${cardGrafico('g-alertas', 'Avisos INMET por mês (2026)',
        'Nov–dez completos; abr–out é amostra de snapshots e subestima o período.',
        alertas.meta, 'alertas.html')}
      ${cardGrafico('g-temp', 'Temperatura máxima ERA5 — 90 dias (modelo)',
        `Máxima do período ${nf(Math.max(...clima.era5_ultimos_90d.map(r => r.temp_max || 0)))} °C. Reanálise, não estação.`,
        clima.meta, 'cronograma.html')}
      ${cardGrafico('g-urbana', 'Área urbana 1985–2025 (ha)',
        `De ${ni(urbana[0][1])} ha em ${urbana[0][0]} para ${ni(urbana.at(-1)[1])} ha em ${urbana.at(-1)[0]}: mais área impermeabilizada sobre a mesma rede de drenagem.`,
        terr.meta, 'territorio.html')}
      ${card('Dias de chuva forte no ano', `${a.ano.dias_25mm} dias ≥ 25 mm`,
        `${a.ano.dias_10mm} dias ≥ 10 mm e ${a.ano.dias_50mm} dias ≥ 50 mm em ${a.ano.ano} (${a.ano.dias_com_leitura} dias com leitura). Limiar de 25 mm/dia é o que historicamente pressiona microdrenagem e encostas no município.`,
        chuva.meta, 'chuva.html')}
      ${card('População em alta vulnerabilidade', `${ni(ipvsAlta)} pessoas`,
        `${nf(100 * ipvsAlta / ipvsTotal)}% da população em domicílios particulares (IPVS 2022, alta + muito alta). É o contingente prioritário para cruzar com mancha de inundação e suscetibilidade.`,
        terr.meta, 'territorio.html')}
      ${card('Desastres registrados (Atlas)', `${alertas.atlas_totais.registros} registros`,
        `2006–2024: ${ni(alertas.atlas_totais.desabrigados)} desabrigados e ${ni(alertas.atlas_totais.desalojados)} desalojados somados. Registro depende de informe municipal.`,
        alertas.meta, 'alertas.html')}
      ${card('Focos de queimada 2026', `${clima.queimadas.length} focos`,
        'Pixel quente de satélite, não área queimada; vários satélites veem o mesmo incêndio. Série comparável pede satélite de referência.',
        clima.meta, 'alertas.html')}
    </div>`;
  grafico('g-mes-normal', 'bar', mesesAno.map(m => MESES[m.mes - 1]),
    [barra('Medido (ANA)', mesesAno.map(m => m.total_mm), CORES.azul),
     linha('Normal (modelo)', mesesAno.map(m => m.normal_mm), CORES.vermelho)], {unidade: 'mm'});
  const comp = chuva.comparativo_ano_ate_data.filter(x => x.dias_com_leitura > 300 || x.ano === a.ano.ano);
  grafico('g-acum-anos', 'bar', comp.map(x => x.ano),
    [barra('Acumulado até a data (mm)', comp.map(x => x.acumulado_mm), comp.map(x => x.ano === a.ano.ano ? CORES.vermelho : CORES.azulClaro))], {unidade: 'mm'});
  const ult180 = par.serie.slice(-180);
  grafico('g-paraiba', 'line', ult180.map(r => dataBR(r[0]).slice(0, 5)),
    [linha('Vazão m³/s', ult180.map(r => r[2]), CORES.azul),
     linha('Mediana da série', ult180.map(() => par.vazao_m3s.mediana), CORES.cinza, {borderDash: [5, 4]}),
     linha('p90 da série', ult180.map(() => par.vazao_m3s.p90), CORES.ambar, {borderDash: [5, 4]})], {unidade: 'm³/s'});
  const mot180 = mot.serie.slice(-180);
  grafico('g-mottas', 'line', mot180.map(r => dataBR(r[0]).slice(0, 5)),
    [linha('Cota média (m)', mot180.map(r => r[1]), CORES.verde),
     linha('Extravasamento', mot180.map(() => 582.14), CORES.vermelho, {borderDash: [5, 4]})], {unidade: 'm'});
  grafico('g-reserv', 'bar', ['Paraibuna', 'Santa Branca', 'Jaguari', 'Funil'],
    [barra('Volume útil %', ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'].map(n => reserv.reservatorios[n].atual.volume_util_pct),
      [CORES.azul, CORES.azul, CORES.azul, CORES.cinza])], {unidade: '%', yMax: 110});
  grafico('g-alertas', 'bar', alertas.inmet_por_mes.map(m => m.mes.slice(5) + '/' + m.mes.slice(2, 4)),
    [barra('Avisos', alertas.inmet_por_mes.map(m => m.n), CORES.ambar)], {unidade: 'avisos'});
  grafico('g-temp', 'line', clima.era5_ultimos_90d.map(r => dataBR(r.data).slice(0, 5)),
    [linha('Máxima °C', clima.era5_ultimos_90d.map(r => r.temp_max), CORES.vermelho),
     linha('Mínima °C', clima.era5_ultimos_90d.map(r => r.temp_min), CORES.azulClaro)], {unidade: '°C'});
  grafico('g-urbana', 'line', urbana.map(x => x[0]),
    [linha('Área urbana (ha)', urbana.map(x => x[1]), CORES.roxo, {fill: true})], {unidade: 'ha', maxTicks: 9});
}

/* ================= CHUVA ================= */
async function paginaChuva() {
  const [chuva, cem, clima] = await Promise.all(['chuva', 'cemaden', 'clima'].map(dados));
  const a = chuva.atual;
  /* Leitura do momento: ano e mês atuais contra a série e contra a normal. */
  const compValidos = chuva.comparativo_ano_ate_data.filter(x => x.dias_com_leitura > 300);
  const compOrd = [...compValidos].sort((x, y) => y.acumulado_mm - x.acumulado_mm);
  const posAno = compOrd.findIndex(x => x.ano === a.ano.ano) + 1;
  const segundoAno = compOrd.find(x => x.ano !== a.ano.ano);
  const anosCompletos = chuva.anos.filter(x => x.completo);
  const maiorAnoCompleto = anosCompletos.reduce((m, x) => x.total_mm > m.total_mm ? x : m, anosCompletos[0]);
  const normalAnual = chuva.normais.reduce((t, n) => t + n.precipitacao_mm, 0);
  const mesesAnt = chuva.meses.filter(m => !(m.ano === a.mes.ano && m.mes === a.mes.mes)).slice(-3);
  const mesmoMesAnt = chuva.meses.filter(m => m.mes === a.mes.mes && m.ano < a.mes.ano && m.dias_com_leitura >= 25);
  const solo30 = a.acumulados['30d'].total_mm, solo90 = a.acumulados['90d'].total_mm;
  const cem96max = cem.acumulados_atuais.reduce((m, e) => (e.acc_96h ?? 0) > (m?.acc_96h ?? -1) ? e : m, null);
  const leituraMomento = `
    <div class="card-obs mb-3" style="border-top:5px solid #14607a">
      <div class="rotulo"><i class="bi bi-speedometer2"></i> Leitura do momento — como está a chuva agora</div>
      <p class="leitura">Em linguagem simples: <strong>${a.ano.ano} já é o ano mais chuvoso da série até esta data</strong> e o solo está
      encharcado. O mês atual ainda está perto do normal, mas vem depois de meses muito acima da média, então qualquer chuva nova
      escoa rápido e merece atenção. Último dia fechado: <strong>${dataBR(a.data)}</strong>.</p>
      <div class="row g-3">
        <div class="col-lg-4"><div class="border rounded p-3 h-100">
          <div class="rotulo"><i class="bi bi-calendar3"></i> O ano de ${a.ano.ano} contra os outros anos</div>
          <div class="valor">${nf(a.ano.total_mm, 0)} mm</div>
          <div class="leitura">${posAno}º maior acumulado até ${dataBR(a.data).slice(0, 5)} entre os ${compValidos.length} anos comparáveis
          (mais de 300 dias com leitura)${segundoAno ? `; o segundo é ${segundoAno.ano}, com ${nf(segundoAno.acumulado_mm, 0)} mm` : ''}.
          Já passou a normal de um ano inteiro (${nf(normalAnual, 0)} mm, modelo) em ${nf(a.pct_normal_anual, 0)}%, e já supera o maior
          ano completo da série, ${maiorAnoCompleto.ano} (${nf(maiorAnoCompleto.total_mm, 0)} mm), ainda faltando dias para fechar o ano.
          Foram ${a.ano.dias_chuva} dias com chuva, ${a.ano.dias_25mm} dias fortes (≥ 25 mm) e ${a.ano.dias_50mm} dia(s) muito forte(s) (≥ 50 mm).</div>
          ${seloRisco(a.pct_normal_anual > 130 ? 2 : a.pct_normal_anual > 110 ? 1 : 0,
            a.pct_normal_anual > 110 ? 'ano muito acima do normal: solo e rios respondem mais rápido' : 'ano dentro do esperado')}
        </div></div>
        <div class="col-lg-4"><div class="border rounded p-3 h-100">
          <div class="rotulo"><i class="bi bi-calendar-month"></i> ${MESES_L[a.mes.mes - 1]} contra os meses anteriores</div>
          <div class="valor">${nf(a.mes.total_mm)} mm <span class="fs-6 text-muted">em ${a.mes.dias_com_leitura} dias</span></div>
          <div class="leitura">Isso é ${nf(a.mes.pct_normal, 0)}% da normal do mês inteiro (${nf(a.mes.normal_mm, 0)} mm, modelo), com
          ${a.mes.dias_chuva} dias de chuva e maior dia de ${nf(a.mes.maior_dia_mm)} mm.
          Meses anteriores: ${mesesAnt.map(m => `${MESES[m.mes - 1]}/${String(m.ano).slice(2)} ${nf(m.total_mm, 0)} mm (${nf(m.pct_normal, 0)}% da normal)`).join('; ')}.
          ${mesmoMesAnt.length ? `Nos mesmos meses de anos anteriores da série: ${mesmoMesAnt.map(m => `${m.ano} ${nf(m.total_mm, 0)} mm`).join('; ')}.` : ''}</div>
          ${seloRisco(a.mes.pct_normal > 130 ? 2 : a.mes.pct_normal > 110 ? 1 : 0,
            a.mes.pct_normal > 110 ? 'mês acima do normal' : 'mês perto do normal — o problema é o que veio antes')}
        </div></div>
        <div class="col-lg-4"><div class="border rounded p-3 h-100">
          <div class="rotulo"><i class="bi bi-exclamation-triangle"></i> Alertas para ler estes números</div>
          <ul class="leitura mb-2">
            <li><strong>Solo encharcado:</strong> ${nf(solo30, 0)} mm em 30 dias e ${nf(solo90, 0)} mm em 90 dias. Acima de 300 mm em 30 dias
            tratamos como solo saturado: a água não infiltra e vira enxurrada e cheia de córrego mais depressa.</li>
            ${cem96max ? `<li><strong>Chuva por bairro:</strong> maior acumulado CEMADEN em 96 h foi no ${esc(cem96max.nome_estacao)},
            ${nf(cem96max.acc_96h)} mm. Chuva localizada pode alagar um bairro sem aparecer igual na estação ANA.</li>` : ''}
            <li><strong>Comparação honesta:</strong> 2021 e 2022 têm falhas longas na estação e não entram em recorde; dia sem leitura não é dia sem chuva.</li>
            <li><strong>Normal é modelo:</strong> os percentuais usam a normal Climate-Data.org 1991–2021 como régua, não uma estação antiga da cidade.</li>
          </ul>
          ${seloRisco(solo30 > 300 ? 2 : solo30 > 200 ? 1 : 0,
            solo30 > 300 ? 'solo saturado: atenção a enxurrada e encosta' : 'solo sem saturação crítica')}
        </div></div>
      </div>
      ${fonte(chuva.meta)}
    </div>`;
  $('#conteudo').innerHTML = `
    <h1>Chuva — série histórica</h1>
    <p class="subtitulo">Estação ANA 58204000, diária desde dez/2018. Dia sem leitura não é zero: entra como falha e sai das comparações.
    Normal climatológica é do Climate-Data.org 1991–2021 (modelo), usada só como referência de percentual.</p>
    ${leituraMomento}
    <h2>Dados históricos</h2>
    <div class="row row-cols-1 row-cols-md-2 row-cols-xl-4 g-3">
      ${card('Acumulado do ano', `${nf(a.ano.total_mm)} mm`, `${nf(a.pct_normal_anual, 0)}% da normal anual; ${a.ano.dias_chuva} dias com chuva (≥ 0,2 mm) em ${a.ano.dias_com_leitura} dias com leitura.`, chuva.meta)}
      ${card('Maior chuva diária da série', `${nf(chuva.extremos_diarios[0].mm)} mm`, `Em ${dataBR(chuva.extremos_diarios[0].data)}. Os 10 maiores dias somam ${nf(chuva.extremos_diarios.slice(0, 10).reduce((s, r) => s + r.mm, 0), 0)} mm.`, chuva.meta)}
      ${card('Janela de 30 dias recorde', `${nf(chuva.janelas_recordes['30d'].total_mm)} mm`, `De ${dataBR(chuva.janelas_recordes['30d'].inicio)} a ${dataBR(chuva.janelas_recordes['30d'].fim)}. Encharcamento prolongado é o que antecede movimento de massa e cheia de várzea.`, chuva.meta)}
      ${card('Sequências extremas', `${chuva.sequencia_chuvosa.dias} dias chovendo`,
        `Maior sequência com chuva: ${dataBR(chuva.sequencia_chuvosa.inicio)} a ${dataBR(chuva.sequencia_chuvosa.fim)}. Maior sequência seca: ${chuva.sequencia_seca.dias} dias (${dataBR(chuva.sequencia_seca.inicio)} a ${dataBR(chuva.sequencia_seca.fim)}).`, chuva.meta)}
    </div>
    <h2>Totais anuais e limiares</h2>
    ${tabela(['Ano', 'Total (mm)', 'Dias c/ leitura', 'Sem leitura', 'Dias ≥ 0,2', '≥ 10 mm', '≥ 25 mm', '≥ 50 mm', 'Maior dia (mm)', 'Comparável'],
      chuva.anos.map(x => [x.ano, nf(x.total_mm), x.dias_com_leitura, x.dias_sem_leitura, x.dias_chuva, x.dias_10mm, x.dias_25mm, x.dias_50mm, nf(x.maior_dia_mm), x.completo ? 'sim' : '<strong>não</strong>']))}
    <div class="row g-3 mt-1">
      <div class="col-lg-6">${cardGrafico('g-mensal', 'Chuva mensal medida × normal (mm)', 'Barras: ANA. Linha: normal modelada do mês.', chuva.meta, null, 'grafico-medio')}</div>
      <div class="col-lg-6">${cardGrafico('g-clim', 'Climatologia mensal da série × normal', 'Mediana dos meses com ≥ 25 dias de leitura na série ANA, contra a normal modelada.', chuva.meta, null, 'grafico-medio')}</div>
    </div>
    <h2>Extremos diários e janelas recordes</h2>
    <div class="row g-3">
      <div class="col-lg-6"><div class="card-obs"><div class="rotulo">20 maiores chuvas diárias</div>
        ${tabela(['Data', 'mm', 'Leituras 15 min'], chuva.extremos_diarios.slice(0, 20).map(r => [dataBR(r.data), nf(r.mm), r.leituras ?? '—']))}
        ${fonte(chuva.meta)}</div></div>
      <div class="col-lg-6"><div class="card-obs"><div class="rotulo">Maior acumulado por janela móvel</div>
        ${tabela(['Janela', 'Total (mm)', 'Início', 'Fim'], Object.entries(chuva.janelas_recordes).map(([k, v]) => [k, nf(v.total_mm), dataBR(v.inicio), dataBR(v.fim)]))}
        <div class="leitura">Distribuição dos dias com chuva (n=${ni(chuva.distribuicao_diaria.n)}): mediana ${nf(chuva.distribuicao_diaria.mediana)} mm,
        p90 ${nf(chuva.distribuicao_diaria.p90)} mm, p95 ${nf(chuva.distribuicao_diaria.p95)} mm, p99 ${nf(chuva.distribuicao_diaria.p99)} mm.
        Ou seja, dia acima de ${nf(chuva.distribuicao_diaria.p95)} mm está entre os 5% mais chuvosos da série.</div>
        ${fonte(chuva.meta)}</div></div>
    </div>
    <h2>Pluviômetros CEMADEN por bairro</h2>
    <p class="subtitulo">Três estações urbanas, retroativo 2020–2026. Soma anual só é comparável junto com a contagem de leituras:
    ano completo teria cerca de 8.760 leituras horárias por estação.</p>
    ${Object.entries(cem.estacoes).map(([nome, e]) => `<h3>${esc(nome)} (cód. ${e.cod})</h3>
      ${tabela(['Ano', 'Total (mm)', 'Dias', 'Leituras horárias', 'Maior dia (mm)'],
        e.anos.map(x => [x.ano, nf(x.total_mm), x.dias, ni(x.leituras), nf(x.maior_dia_mm)]))}`).join('')}
    ${fonte(cem.meta)}
    <h2>Contexto ENSO — El Niño e La Niña explicados</h2>
    <div class="row g-3">
      <div class="col-lg-6">${cardGrafico('g-oni', 'Oceanic Niño Index — últimas 24 temporadas',
        `Atual: ${nf(clima.oni_atual.oni, 2)} (${esc(clima.oni_atual.fase)}, ${esc(clima.oni_atual.temporada)}/${clima.oni_atual.ano}). Barras vermelhas: El Niño; azuis: La Niña; cinzas: neutro.`,
        clima.meta, null, 'grafico-medio')}</div>
      <div class="col-lg-6"><div class="card-obs h-100">
        <div class="rotulo"><i class="bi bi-globe-americas"></i> O que esses números querem dizer</div>
        <p class="leitura">O índice ONI mede quanto a superfície do Oceano Pacífico equatorial está mais quente ou mais fria
        que o normal, em graus Celsius, numa média de três meses. É um termômetro do oceano, não uma previsão para a cidade.</p>
        ${tabela(['Valor do ONI', 'Nome', 'O que significa'],
          [['≥ +0,5 °C', '<strong>El Niño</strong>', 'Pacífico mais quente que o normal'],
           ['entre −0,5 e +0,5 °C', '<strong>Neutro</strong>', 'Pacífico perto do normal'],
           ['≤ −0,5 °C', '<strong>La Niña</strong>', 'Pacífico mais frio que o normal']])}
        <p class="leitura">Hoje o índice está em <strong>${nf(clima.oni_atual.oni, 2)} °C</strong> na temporada
        ${esc(clima.oni_atual.temporada)}/${clima.oni_atual.ano} (trimestre indicado pelas iniciais dos meses), ou seja,
        <strong>${esc(clima.oni_atual.fase)}</strong>${Math.abs(clima.oni_atual.oni) >= 1.5 ? ' forte, bem acima do limiar de +0,5' : ''}.</p>
        <p class="leitura"><strong>Como isso afeta Guaratinguetá:</strong> no Sudeste, El Niño costuma favorecer temperatura acima da
        média e pode aumentar a chuva em parte da estação chuvosa, mas o efeito aqui é indireto e variável de ano para ano.
        Frentes frias e pancadas de verão continuam decidindo o dia a dia. Por isso tratamos o ONI como contexto de fundo:
        ele ajuda a entender um ano quente e chuvoso como o atual, mas <strong>não garante</strong> chuva nem seca nos próximos meses.
        Para decisão, valem a previsão de 7 dias, os avisos do INMET e a chuva medida, na página Guaratinguetá Hoje.</p>
        ${fonte(clima.meta)}
      </div></div>
    </div>`;

  const ult24 = chuva.meses.slice(-24);
  grafico('g-mensal', 'bar', ult24.map(m => `${MESES[m.mes - 1]}/${String(m.ano).slice(2)}`),
    [barra('Medido', ult24.map(m => m.total_mm), CORES.azul), linha('Normal', ult24.map(m => m.normal_mm), CORES.vermelho)], {unidade: 'mm'});
  grafico('g-clim', 'bar', MESES,
    [barra('Mediana da série ANA', chuva.climatologia_mensal.map(m => m.serie.mediana), CORES.azulClaro),
     linha('Normal modelada', chuva.climatologia_mensal.map(m => m.normal_modelo_mm), CORES.vermelho)], {unidade: 'mm'});
  grafico('g-oni', 'bar', clima.oni_recente.map(o => `${o.temporada}/${String(o.ano).slice(2)}`),
    [barra('ONI', clima.oni_recente.map(o => o.oni), clima.oni_recente.map(o => o.oni >= 0.5 ? CORES.vermelho : o.oni <= -0.5 ? CORES.azul : CORES.cinza))], {unidade: '°C anomalia'});
}

/* ================= RIOS E REPRESAS ================= */
async function paginaRios() {
  const [rios, reserv] = await Promise.all(['rios', 'reservatorios'].map(dados));
  const par = rios.paraiba, pia = rios.piagui, mot = rios.sibh['2D-067'], comp = rios.sibh['2D-006'];
  const blocoRio = (r, id) => `
    <div class="card-obs"><div class="rotulo">${esc(r.nome)}</div>
      <div class="valor">${nf(r.atual.vazao_media, 0)} m³/s <span class="fs-6 text-muted">nível ${nf(r.atual.nivel_medio / 100, 2)} m em ${dataBR(r.atual.data)}</span></div>
      <div class="leitura">Percentil da vazão: ${nf(r.vazao_percentil_geral, 0)} na série completa, ${nf(r.vazao_percentil_mes, 0)} no mesmo mês do ano.
      Série: mediana ${nf(r.vazao_m3s.mediana, 0)}, p75 ${nf(r.vazao_m3s.p75, 0)}, p90 ${nf(r.vazao_m3s.p90, 0)}, p99 ${nf(r.vazao_m3s.p99, 0)},
      máxima diária média ${nf(r.vazao_m3s.max, 0)} m³/s (n=${ni(r.vazao_m3s.n)} dias). ${badge(estagioPercentil(r.vazao_percentil_geral))}</div>
      <div class="grafico-medio"><canvas id="${id}"></canvas></div>${fonte(r.meta)}</div>`;
  $('#conteudo').innerHTML = `
    <h1>Rios e represas</h1>
    <p class="subtitulo">Nível e vazão medidos, situação em percentil da própria série (sem cota de alerta oficial publicada para estas réguas,
    o percentil é a referência honesta), e a operação dos reservatórios de montante com a defasagem até Guaratinguetá.</p>
    <div class="row g-3">
      <div class="col-lg-6">${blocoRio(par, 'g-par')}</div>
      <div class="col-lg-6">${blocoRio(pia, 'g-pia')}</div>
      <div class="col-lg-6"><div class="card-obs"><div class="rotulo">${esc(mot.nome)} — SIBH 2D-067</div>
        <div class="valor">${nf(mot.atual.valor_convertido, 2)} m</div>
        <div class="leitura">Máxima do dia ${nf(mot.atual.max_convertido, 2)} m em ${dataBR(mot.atual.data)}, a ${nf(mot.distancia_extravasamento_m, 2)} m do extravasamento (582,14 m).
        Percentil ${nf(mot.percentil_atual, 0)} desde mai/2025 (n=${ni(mot.resumo.n)} dias); máxima da série ${nf(mot.resumo.max, 2)} m.</div>
        <div class="grafico-medio"><canvas id="g-mot"></canvas></div>${fonte(mot.meta)}</div></div>
      <div class="col-lg-6"><div class="card-obs"><div class="rotulo">${esc(comp.nome)} — SIBH 2D-006</div>
        <div class="valor">${nf(comp.atual.valor_convertido, 0)} cm</div>
        <div class="leitura">Segunda régua do Paraíba no município, independente da ANA, desde 2015. Percentil atual ${nf(comp.percentil_atual, 0)}
        (mediana ${nf(comp.resumo.mediana, 0)} cm, p90 ${nf(comp.resumo.p90, 0)} cm, máxima ${nf(comp.resumo.max, 0)} cm, n=${ni(comp.resumo.n)}).</div>
        <div class="grafico-medio"><canvas id="g-comp"></canvas></div>${fonte(comp.meta)}</div></div>
    </div>
    <h2>Reservatórios do Paraíba do Sul (ONS)</h2>
    ${tabela(['Reservatório', 'Posição', 'Volume útil', 'Nível montante', 'Afluente', 'Defluente', 'Turbinada', 'Vertida', 'Volume no mesmo dia, anos anteriores (mediana)'],
      ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'].map(n => { const r = reserv.reservatorios[n], u = r.atual;
        return [esc(r.nome), r.montante_de_guaratingueta ? 'montante' : 'jusante', `${nf(u.volume_util_pct)}%`, `${nf(u.nivel_montante, 2)} m`,
          `${nf(u.vazao_afluente, 0)} m³/s`, `${nf(u.vazao_defluente, 0)} m³/s`, `${nf(u.vazao_turbinada, 0)} m³/s`, `${nf(u.vazao_vertida, 0)} m³/s`,
          `${nf(r.volume_mesmo_dia_anos_anteriores.mediana)}% (n=${r.volume_mesmo_dia_anos_anteriores.n})`]; }))}
    <div class="row g-3">
      <div class="col-lg-7">${cardGrafico('g-vol', 'Volume útil mensal 2015–2026 (%)', 'Média mensal do volume útil. Jaguari acima de 100% indica operação acima do volume útil de referência, com vertimento.', reserv.meta, null, 'grafico-medio')}</div>
      <div class="col-lg-5"><div class="card-obs"><div class="rotulo">Defasagem montante → Guaratinguetá</div>
        ${secaoRel('bi-graph-up', 'Correlação com a vazão em Guaratinguetá', tabela(['Defasagem (dias)', 'Correlação r', 'n'], reserv.correlacao_defluencia_vazao_guaratingueta.map(c => [c.defasagem_dias, nf(c.r, 3), ni(c.n)])))}
        <div class="leitura">${esc(reserv.leitura)}</div>${fonte(reserv.meta)}</div></div>
    </div>
    <h2>Maiores vazões diárias do Paraíba em Guaratinguetá</h2>
    ${tabela(['Data', 'Nível médio (m)', 'Nível máximo (m)', 'Vazão média (m³/s)', 'Vazão máxima (m³/s)'],
      par.maiores_vazoes.map(r => [dataBR(r.data), nf(r.nivel_medio / 100, 2), nf(r.nivel_max / 100, 2), nf(r.vazao_media, 0), nf(r.vazao_max, 0)]))}
    ${fonte(par.meta)}`;
  const serie = (id, r, cor) => { const s = r.serie.slice(-365);
    grafico(id, 'line', s.map(x => dataBR(x[0]).slice(0, 5)), [linha('Vazão m³/s', s.map(x => x[2]), cor)], {unidade: 'm³/s'}); };
  serie('g-par', par, CORES.azul); serie('g-pia', pia, CORES.verde);
  grafico('g-mot', 'line', mot.serie.map(x => dataBR(x[0]).slice(0, 5)),
    [linha('Cota média', mot.serie.map(x => x[1]), CORES.verde), linha('Extravasamento', mot.serie.map(() => 582.14), CORES.vermelho, {borderDash: [5, 4]})], {unidade: 'm'});
  const comp365 = comp.serie.slice(-365);
  grafico('g-comp', 'line', comp365.map(x => dataBR(x[0]).slice(0, 5)), [linha('Nível cm', comp365.map(x => x[1]), CORES.roxo)], {unidade: 'cm'});
  const meses = reserv.reservatorios.PARAIBUNA.serie_mensal.map(x => x[0]);
  grafico('g-vol', 'line', meses, ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'].map((n, i) =>
    linha(reserv.reservatorios[n].nome, reserv.reservatorios[n].serie_mensal.map(x => x[1]),
      [CORES.azul, CORES.verde, CORES.ambar, CORES.cinza][i])), {unidade: '%', maxTicks: 14});
}

/* ================= ALERTAS E DESASTRES ================= */
async function paginaAlertas() {
  const [alertas, chuva, planos, rios, cem, clima] = await Promise.all(['alertas', 'chuva', 'planos', 'rios', 'cemaden', 'clima'].map(dados));
  const chuvaPorData = Object.fromEntries(chuva.serie_diaria);
  $('#conteudo').innerHTML = `
    <h1>Alertas e desastres</h1>
    <p class="subtitulo">Avisos do INMET que abrangem Guaratinguetá, SMS da Defesa Civil recebidos no aparelho, alertas CEMADEN e o registro
    histórico de desastres do Atlas (S2iD). Cobertura desigual por fonte: ver ressalvas em cada bloco.</p>
    <h2>Vigentes agora (snapshot)</h2>
    ${alertas.inmet_vigentes.length ? tabela(['Fenômeno', 'Severidade', 'Início', 'Fim', 'Riscos'],
      alertas.inmet_vigentes.map(v => [esc(v.descricao), esc(v.severidade), esc(String(v.inicio).slice(0, 16).replace('T', ' ')),
        esc(String(v.fim).slice(0, 16).replace('T', ' ')), esc(v.riscos || '—')]))
      : '<div class="alert alert-success">Nenhum aviso vigente no snapshot.</div>'}
    <div class="row g-3">
      <div class="col-lg-6">${cardGrafico('g-fen', 'Avisos INMET 2026 por fenômeno e severidade',
        'Contagem de avisos, não de dias: avisos renovados contam de novo. Nov–dez completos; abr–out amostra.', alertas.meta, null, 'grafico-medio')}</div>
      <div class="col-lg-6"><div class="card-obs"><div class="rotulo">Defesa Civil — SMS 40199 por tipo</div>
        ${tabela(['Tipo', 'Mensagens'], alertas.defesa_civil_por_tipo.map(t => [esc(t.tipo), t.n]))}
        <div class="leitura">${alertas.defesa_civil.length} mensagens de ${dataBR(alertas.defesa_civil[0]?.data_hora)} a ${dataBR(alertas.defesa_civil.at(-1)?.data_hora)}.
        Alertas CEMADEN registrados para o município até o snapshot: ${alertas.cemaden_alertas_registrados} (coleta horária ativa; zero registrado não é zero risco).</div>
        ${fonte(alertas.meta)}</div></div>
    </div>
    ${blocoTamandare(planos, rios, cem, chuva)}
    ${blocoQueimadas(planos, clima)}
    <h2>Atlas de Desastres — registros de Guaratinguetá</h2>
    ${tabela(['Data', 'Tipo (COBRADE)', 'Óbitos', 'Desabrigados', 'Desalojados', 'Danos materiais (R$)', 'Chuva ANA no dia (mm)'],
      alertas.atlas.map(r => [dataBR(r.data_iso), `${esc(r.tipo_desastre)} (${esc(r.cod_cobrade)})`, ni(r.obitos), ni(r.desabrigados),
        ni(r.desalojados), r.danos_materiais ? ni(Math.round(r.danos_materiais)) : '—',
        chuvaPorData[r.data_iso] !== undefined && chuvaPorData[r.data_iso] !== null ? nf(chuvaPorData[r.data_iso]) : 'sem série']))}
    <div class="leitura">Totais: ${alertas.atlas_totais.registros} registros, ${ni(alertas.atlas_totais.obitos)} óbitos,
    ${ni(alertas.atlas_totais.desabrigados)} desabrigados, ${ni(alertas.atlas_totais.desalojados)} desalojados.
    Valores monetários nominais da época, sem correção. Chuva do dia só existe na série ANA a partir de dez/2018.</div>
    ${fonte(alertas.meta)}
    <h2>Histórico de avisos INMET</h2>
    ${tabela(['Início', 'Fenômeno', 'Severidade', 'Fim'],
      alertas.inmet_todos.slice().reverse().slice(0, 60).map(v => [esc(String(v.inicio).slice(0, 16).replace('T', ' ')),
        esc(v.descricao), esc(v.severidade), esc(String(v.fim).slice(0, 16).replace('T', ' '))]))}`;
  grafico('g-fen', 'bar', alertas.inmet_por_fenomeno_severidade.map(x => `${x.fenomeno} · ${x.severidade}`),
    [barra('Avisos', alertas.inmet_por_fenomeno_severidade.map(x => x.n), CORES.ambar)], {unidade: 'avisos'});
}

/* ================= TERRITÓRIO ================= */
async function paginaTerritorio() {
  const [terr, planos, chuvaT, riosT] = await Promise.all(['territorio', 'planos', 'chuva', 'rios'].map(dados));
  const nomeClasse = {'3': 'Floresta', '9': 'Silvicultura', '11': 'Área alagável', '12': 'Campo', '15': 'Pastagem',
    '21': 'Mosaico de usos', '24': 'Área urbana', '25': 'Outras não vegetadas', '33': 'Rios e lagos',
    '39': 'Agricultura (soja)', '41': 'Agricultura (outras temporárias)', '46': 'Agricultura (café)', '48': 'Agricultura (perene)'};
  const classes = Object.entries(terr.mapbiomas).sort((a, b) => b[1].serie.at(-1)[1] - a[1].serie.at(-1)[1]);
  const ipvsTotal = terr.ipvs_2022.reduce((s, g) => s + g.n_pessoas, 0);
  $('#conteudo').innerHTML = `
    <h1>Território</h1>
    <p class="subtitulo">Como o município mudou por dentro: cobertura e uso da terra desde 1985, população, PIB e vulnerabilidade social.
    É a camada que explica por que a mesma chuva alaga mais hoje do que há quarenta anos.</p>
    <div class="row g-3">
      <div class="col-lg-7">${cardGrafico('g-mb', 'Cobertura e uso da terra 1985–2025 (ha)',
        'Classes principais do MapBiomas Coleção 11. Área urbana mais que dobrou; floresta se recupera desde o fim dos anos 1990; pastagem segue sendo a maior classe.', terr.meta, null, 'grafico-alto')}</div>
      <div class="col-lg-5"><div class="card-obs"><div class="rotulo">Classes em 2025 e variação desde 1985</div>
        ${tabela(['Classe', '1985 (ha)', '2025 (ha)', 'Variação'],
          classes.map(([id, cl]) => [esc(nomeClasse[id] || cl.nivel2 || cl.nivel1), ni(cl.serie[0][1]), ni(cl.serie.at(-1)[1]),
            `${cl.serie.at(-1)[1] - cl.serie[0][1] >= 0 ? '+' : ''}${ni(cl.serie.at(-1)[1] - cl.serie[0][1])} ha`]))}
        ${fonte(terr.meta)}</div></div>
      <div class="col-lg-6">${cardGrafico('g-pop', 'População estimada e PIB municipal',
        'Anos de censo sem estimativa ficam vazios, não zero. PIB a preços correntes, sem deflacionar.', terr.meta, null, 'grafico-medio')}</div>
      <div class="col-lg-6"><div class="card-obs"><div class="rotulo">Vulnerabilidade social — IPVS 2022</div>
        ${tabela(['Grupo', 'Pessoas', '%', 'Domicílios', 'Setores'],
          terr.ipvs_2022.map(g => [esc(g.grupo), ni(g.n_pessoas), nf(100 * g.n_pessoas / ipvsTotal) + '%', ni(g.n_domicilios), g.n_setores]))}
        <div class="leitura">Alta + muito alta: ${ni(terr.ipvs_2022.filter(g => g.grupo.includes('Alta')).reduce((s, g) => s + g.n_pessoas, 0))} pessoas.
        Cruzar com suscetibilidade e mancha de inundação nos <a href="mapas.html">Mapas</a> e na <a href="simulacao.html">Simulação</a>.</div>
        ${fonte(terr.meta)}</div></div>
    </div>
    <h2>Áreas de Preservação Permanente (FBDS)</h2>
    <div class="row row-cols-1 row-cols-md-2 row-cols-xl-4 g-3">
      ${card('APP total', `${ni(terr.fbds.app_total_ha)} ha`, 'Cerca de um quarto do município, ao longo dos cursos d’água e nascentes.', terr.meta, 'mapas.html')}
      ${card('APP antropizada', `${ni(terr.fbds.app_antropizada_ha)} ha`, `${nf(100 * terr.fbds.app_antropizada_ha / terr.fbds.app_total_ha, 0)}% da APP está ocupada por uso antrópico, não por vegetação.`, terr.meta, 'mapas.html')}
      ${card('Rede de drenagem mapeada', `${nf(terr.fbds.rios_simples_km, 0)} km`, `${ni(terr.fbds.rios_simples_trechos)} trechos de rios simples e ${ni(terr.fbds.nascentes)} nascentes na base FBDS.`, terr.meta, 'mapas.html')}
      ${card('APP edificada', `${ni(terr.fbds.app_edificada_ha)} ha`, 'Construção dentro de APP: passivo de fiscalização e risco direto em cheia de ribeirão.', terr.meta, 'mapas.html')}
    </div>
    ${blocoPMMA(planos, terr)}
    ${blocoAbastecimento(planos, chuvaT, riosT)}
    ${blocoMacrodrenagem(planos)}`;
  const principais = ['15', '3', '24', '9', '21'];
  grafico('g-mb', 'line', terr.mapbiomas['15'].serie.map(x => x[0]),
    principais.map((id, i) => linha(nomeClasse[id], terr.mapbiomas[id].serie.map(x => x[1]),
      [CORES.ambar, CORES.verde, CORES.vermelho, CORES.roxo, CORES.cinza][i])), {unidade: 'ha', maxTicks: 9});
  grafico('g-pop', 'bar', terr.contexto_municipal.map(r => r.ano),
    [barra('População estimada', terr.contexto_municipal.map(r => r.populacao_estimada_ibge), CORES.azulClaro)], {unidade: 'habitantes', maxTicks: 13});
}

/* ================= CRONOGRAMA OPERACIONAL ================= */
async function paginaCronograma() {
  const [chuva, clima, alertas, planos] = await Promise.all(['chuva', 'clima', 'alertas', 'planos'].map(dados));
  const aptidao = m => {
    const n = chuva.normais[m - 1], clim = chuva.climatologia_mensal[m - 1];
    const chuvaMes = clim.serie.mediana ?? n.precipitacao_mm;
    const nivel = chuvaMes < 60 ? ['Favorável', 'est-normal'] : chuvaMes < 130 ? ['Atenção', 'est-atencao'] : ['Crítico', 'est-critico'];
    return {n, clim, nivel};
  };
  $('#conteudo').innerHTML = `
    <h1>Cronograma operacional</h1>
    <div id="condicoes-hoje"><div class="card-obs mb-3"><div class="rotulo"><i class="bi bi-clipboard2-check"></i>
      Condições de trabalho hoje</div><p class="text-muted mb-0">Buscando a previsão do dia…</p></div></div>
    <p class="subtitulo">Janela de obra por mês a partir da chuva medida (mediana da série ANA) e da normal modelada.
    Critério declarado: mediana mensal &lt; 60 mm favorável; 60–130 mm atenção; &gt; 130 mm crítico para serviços sensíveis a chuva
    (pavimentação, terraplanagem, pintura, concretagem). Drenagem e zeladoria seguem o ano todo, com reforço preventivo de setembro a novembro.</p>
    ${tabela(['Mês', 'Normal chuva (mm)', 'Mediana série ANA (mm)', 'Dias chuvosos (normal)', 'Temp. média normal', 'Umidade normal', 'Aptidão geral'],
      MESES_L.map((nome, i) => { const {n, clim, nivel} = aptidao(i + 1);
        return [nome, nf(n.precipitacao_mm, 0), nf(clim.serie.mediana), nf(n.dias_chuvosos, 0), `${nf(n.temp_media)} °C`, `${nf(n.umidade_pct, 0)}%`, badge(nivel)]; }))}
    <div class="row g-3">
      <div class="col-lg-6">${cardGrafico('g-cron', 'Chuva normal × mediana medida, por mês', 'Onde a mediana da série supera a normal modelada, o planejamento pela normal subestima a chuva.', chuva.meta, null, 'grafico-medio')}</div>
      <div class="col-lg-6">${cardGrafico('g-era5clim', 'Temperatura e umidade mensais ERA5 (modelo)',
        'Médias 2018–2026 da reanálise. Serve para janela térmica de concretagem e pintura; não é estação.', clima.meta, null, 'grafico-medio')}</div>
    </div>
    ${blocoQueimadas(planos, clima)}
    <h2>Leitura operacional</h2>
    <div class="card-obs">
      <p><strong>Maio a agosto</strong> é a janela estrutural: menor chuva, menor umidade, solo mais seco. Pavimentação, terraplanagem e obras de drenagem de maior porte devem ser programadas para fechar antes de setembro.</p>
      <p><strong>Setembro a novembro</strong> é a transição que mais engana: a chuva volta antes do verão e, na série recente, setembro e novembro já foram meses recordes. É o período de limpar boca de lobo, desassorear trecho crítico e revisar motobomba, não de abrir frente nova de terraplanagem.</p>
      <p><strong>Dezembro a março</strong> concentra a chuva e os dias ≥ 25 mm. Serviço sensível só com janela curta confirmada na previsão e plano de contingência; a prioridade vira resposta a alagamento, queda de árvore e erosão.</p>
      ${fonte(chuva.meta)}</div>
    <h2>Fontes das recomendações de segurança</h2>
    <div class="card-obs"><ul class="leitura mb-0">
      <li>BRASIL. Ministério do Trabalho e Emprego. <strong>NR-6</strong> — Equipamento de Proteção Individual (EPI). Disponível em: https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/participacao-social/conselhos-e-orgaos-colegiados/comissao-tripartite-partitaria-permanente/normas-regulamentadoras/normas-regulamentadoras-vigentes. Acesso em: ${dataABNT()}.</li>
      <li>BRASIL. Ministério do Trabalho e Emprego. <strong>NR-9</strong> — Avaliação e controle das exposições ocupacionais a agentes físicos, químicos e biológicos. Disponível no mesmo endereço das normas regulamentadoras vigentes. Acesso em: ${dataABNT()}.</li>
      <li>BRASIL. Ministério do Trabalho e Emprego. <strong>NR-10</strong> — Segurança em instalações e serviços em eletricidade. Acesso em: ${dataABNT()}.</li>
      <li>BRASIL. Ministério do Trabalho e Emprego. <strong>NR-15, Anexo 3</strong> — Limites de tolerância para exposição ao calor. Acesso em: ${dataABNT()}.</li>
      <li>BRASIL. Ministério do Trabalho e Emprego. <strong>NR-18</strong> — Segurança e saúde no trabalho na indústria da construção. Acesso em: ${dataABNT()}.</li>
      <li>BRASIL. Ministério do Trabalho e Emprego. <strong>NR-35</strong> — Trabalho em altura. Acesso em: ${dataABNT()}.</li>
      <li>Previsão do dia: Open-Meteo (modelo), com reserva CPTEC/INPE e INMET do snapshot; avisos vigentes: INMET.</li>
    </ul>
    <p class="leitura mt-2 mb-0">As recomendações do card são orientação geral de planejamento a partir da previsão e dos avisos.
    A decisão de parar ou liberar uma frente é do responsável pela obra, com avaliação no local, conforme as normas citadas.</p></div>`;
  carregarCondicoesHoje(clima, alertas);
  grafico('g-cron', 'bar', MESES, [barra('Normal modelada', chuva.normais.map(n => n.precipitacao_mm), CORES.cinza),
    barra('Mediana série ANA', chuva.climatologia_mensal.map(m => m.serie.mediana), CORES.azul)], {unidade: 'mm'});
  grafico('g-era5clim', 'line', MESES, [linha('Temp. máxima média °C', clima.era5_climatologia_mensal.map(m => m.temp_max_media), CORES.vermelho),
    linha('Temp. mínima média °C', clima.era5_climatologia_mensal.map(m => m.temp_min_media), CORES.azulClaro)], {unidade: '°C'});
}


/* Condições de trabalho hoje: previsão do dia + avisos INMET -> recomendações NR. */
async function carregarCondicoesHoje(clima, alertas) {
  const el = document.getElementById('condicoes-hoje'); if (!el) return;
  let hoje = null, fontePrev = '';
  try {
    const url = 'https://api.open-meteo.com/v1/forecast?latitude=-22.8167&longitude=-45.1928'
      + '&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max'
      + '&timezone=America%2FSao_Paulo&forecast_days=1';
    const r = await fetch(url); if (!r.ok) throw new Error('HTTP ' + r.status);
    const d = (await r.json()).daily;
    const [icone, descricao] = WMO[d.weather_code[0]] || ['bi-cloud', ''];
    hoje = {data: d.time[0], icone, descricao, tmin: d.temperature_2m_min[0], tmax: d.temperature_2m_max[0],
      chuva: d.precipitation_sum[0], prob: d.precipitation_probability_max[0], vento: d.wind_speed_10m_max[0],
      trovoada: d.weather_code[0] >= 95};
    fontePrev = 'Open-Meteo (modelo), consultado agora no navegador';
  } catch (e) {
    const p = (clima.previsao_cptec || [])[0];
    if (p) { const [icone, descricao] = COND_CPTEC[p.condicao] || ['bi-cloud', p.condicao];
      hoje = {data: p.data_previsao, icone, descricao, tmin: p.minima, tmax: p.maxima, chuva: null, prob: null, vento: null,
        trovoada: /tempestade|trovoada/i.test(descricao)};
      fontePrev = `reserva do snapshot: CPTEC/INPE coletada em ${dataBR(p.data_coleta)} (sem mm, probabilidade e vento)`; }
  }
  const vig = alertas.inmet_vigentes || [];
  const avCalor = avisosPorTema(vig, 'calor'), avChuva = avisosPorTema(vig, 'chuva');
  if (!hoje) { el.innerHTML = '<div class="alert alert-warning">Previsão do dia indisponível no momento; consulte os avisos do INMET na página Alertas e Desastres antes de liberar frente externa.</div>'; return; }
  const recs = [];
  const nCalor = Math.max(nivelPorLimiares(hoje.tmax, [32, 35, 38]) ?? 0, maxSev(avCalor));
  if (nCalor >= 2) recs.push(['bi-thermometer-sun', nCalor, 'Calor forte — reorganizar a jornada',
    `Máxima prevista de ${nf(hoje.tmax, 0)} °C${avCalor.length ? ' e aviso INMET de ' + avCalor.map(v => esc(v.descricao) + ' (' + esc(v.severidade) + ')').join('; ') : ''}. ` +
    'Concentrar esforço físico pesado na manhã e no fim da tarde, pausas programadas à sombra, água potável à vontade e atenção a sinais de mal-estar. ' +
    'Base: NR-15, Anexo 3 (exposição ao calor) e NR-9 (controle das exposições ocupacionais).']);
  else if (nCalor === 1) recs.push(['bi-thermometer-sun', 1, 'Calor — hidratação e pausas',
    `Máxima prevista de ${nf(hoje.tmax, 0)} °C. Hidratação frequente, sombra nas pausas e EPI adequado ao sol. Base: NR-15, Anexo 3; NR-6 (EPI).`]);
  const chuvaForte = (hoje.chuva !== null && hoje.chuva >= 10) || maxSev(avChuva) >= 2;
  if (hoje.trovoada || maxSev(avChuva) >= 1) recs.push(['bi-cloud-lightning-rain', Math.max(2, maxSev(avChuva)),
    'Raios e tempestade — suspender altura e eletricidade',
    `${esc(hoje.descricao)}${avChuva.length ? '; aviso INMET vigente: ' + avChuva.map(v => esc(v.descricao) + ' (' + esc(v.severidade) + ')').join('; ') : ''}. ` +
    'Com trovoada ou raio próximo, parar trabalho em altura, andaime, telhado e serviço em rede elétrica, e afastar a equipe de árvores e estruturas metálicas até passar. ' +
    'Base: NR-35 (trabalho em altura), NR-10 (eletricidade) e NR-18 (construção).']);
  else if (chuvaForte) recs.push(['bi-cloud-rain-heavy', 2, 'Chuva forte — frente sensível suspensa',
    `Chuva prevista de ${nf(hoje.chuva)} mm hoje. Suspender pavimentação, terraplanagem, pintura e concretagem sem cobertura; ` +
    'redobrar atenção a vala, encosta e margem de córrego. Base: NR-18 (construção) e NR-9 (riscos ocupacionais).']);
  if (hoje.vento !== null && hoje.vento >= 40) recs.push(['bi-wind', hoje.vento >= 60 ? 3 : 2, 'Vento forte — içamento e altura',
    `Rajada máxima prevista de ${nf(hoje.vento, 0)} km/h. Suspender içamento de carga, trabalho em andaime e telhado e fixar material solto. ` +
    'Base: NR-35 (trabalho em altura) e NR-18 (construção).']);
  recs.push(['bi-shield-check', 0, 'EPI e rotina de sempre',
    'Capacete, luva, bota, proteção solar e demais EPIs da função, conferidos antes da frente; DDS rápido sobre o risco do dia. Base: NR-6 (EPI) e NR-18 (construção).']);
  const pior = recs.reduce((m, r) => Math.max(m, r[1]), 0);
  const veredito = pior >= 3 ? 'Dia de atenção máxima: reduzir ou suspender frente externa no pico do risco.'
    : pior === 2 ? 'Dia condicionado: frente externa só com as medidas abaixo e reavaliação ao longo do dia.'
    : pior === 1 ? 'Dia liberado com cuidados: hidratação, EPI e monitoramento do céu.'
    : 'Dia liberado: condições favoráveis ao trabalho externo, mantendo a rotina de segurança.';
  el.innerHTML = `<div class="card-obs mb-3" style="border-top:5px solid ${NIVEIS_SEM[pior].cor}">
    <div class="rotulo"><i class="bi bi-clipboard2-check"></i> Condições de trabalho hoje — ${dataBR(hoje.data)}</div>
    <div class="d-flex flex-wrap align-items-center gap-3">
      <div style="font-size:2.6rem;line-height:1"><i class="bi ${hoje.icone}"></i></div>
      <div><div class="fw-semibold">${esc(hoje.descricao)} · ${nf(hoje.tmin, 0)}° / ${nf(hoje.tmax, 0)} °C</div>
      <div class="leitura">${hoje.chuva === null ? 'Chuva prevista em mm indisponível na reserva' :
        `Chuva prevista ${nf(hoje.chuva)} mm${hoje.prob === null ? '' : ` (probabilidade ${nf(hoje.prob, 0)}%)`}`}` +
        `${hoje.vento === null ? '' : ` · rajada máxima ${nf(hoje.vento, 0)} km/h`}` +
        `${vig.length ? ` · ${vig.length} aviso(s) INMET vigente(s)` : ' · sem aviso INMET vigente no snapshot'}</div></div>
      <div class="ms-auto">${seloRisco(pior, veredito)}</div>
    </div>
    <div class="row g-3 mt-1">${recs.map(([ic, nivel, titulo, texto]) => `
      <div class="col-md-6"><div class="border rounded p-3 h-100" style="border-left:5px solid ${NIVEIS_SEM[nivel].cor} !important">
        <div class="fw-semibold"><i class="bi ${ic}"></i> ${esc(titulo)}</div>
        <div class="leitura">${texto}</div></div></div>`).join('')}
    </div>
    <div class="fonte">Fonte da previsão: ${fontePrev}; avisos: INMET (snapshot). Recomendações fundamentadas nas Normas
    Regulamentadoras do Ministério do Trabalho e Emprego citadas ao final desta página. Orientação de planejamento:
    a decisão de parar ou liberar a frente é do responsável pela obra, com avaliação no local.</div></div>`;
}

/* ================= METODOLOGIA E FONTES ================= */
async function paginaMetodologia() {
  const catalogo = await dados('catalogo');
  $('#conteudo').innerHTML = `
    <h1>Metodologia e fontes</h1>
    <p class="subtitulo">O que entra, de onde vem, o que cada número significa e onde ele falha. Sem isso, painel bonito é só desenho.</p>
    <h2>Regras de leitura</h2>
    <div class="card-obs"><ul class="mb-0">
      <li><strong>Chuva oficial é medida</strong>: ANA 58204000 e pluviômetros CEMADEN. ERA5 e Open-Meteo são modelo e aparecem rotulados.</li>
      <li><strong>Sem leitura não é zero.</strong> Dia com campo vazio sai das somas comparáveis e aparece na cobertura. 2021 e 2022 têm falhas longas na ANA.</li>
      <li><strong>Percentil é da própria série</strong>, porque não há cota oficial de alerta publicada para as réguas locais. Percentil 90 significa: só 10% dos dias da série foram mais altos.</li>
      <li><strong>Normal climatológica é modelo</strong> (Climate-Data.org 1991–2021), referência de percentual, nunca substituto da medição.</li>
      <li><strong>Aviso não é evento.</strong> INMET e Defesa Civil registram alerta emitido; Atlas registra desastre informado pelo município. As três coisas são diferentes e ficam separadas.</li>
      <li><strong>Simulação é triagem</strong>, não previsão: proximidade de setor censitário ao curso d’água, sem modelo hidráulico.</li>
    </ul></div>
    <h2>Inventário do banco</h2>
    ${tabela(['Tabela', 'Registros'], catalogo.tabelas.map(t => [`<code>${esc(t.tabela)}</code>`, ni(t.registros)]))}
    ${fonte(catalogo.meta)}
    <h2>Fontes primárias</h2>
    <div class="card-obs"><ul class="mb-0">
      <li>ANA — telemetria da estação 58204000 (chuva, nível e vazão do Paraíba) e 58212150 (Piagui).</li>
      <li>CEMADEN — pluviômetros Parque Santa Luzia, Jardim Esperança e Jardim São Benedito; alertas de desastre ativos.</li>
      <li>INMET — avisos ativos que abrangem o geocode 3518404 e previsão municipal; CPTEC/INPE — previsão da cidade.</li>
      <li>Defesa Civil — SMS 40199 recebidos no aparelho, texto integral desde 22/10/2026.</li>
      <li>SP Águas/SIBH — Barragem dos Mottas (2D-067), Rio Comprido (2D-006) e pluviômetro D2-088.</li>
      <li>ONS — dados abertos dos reservatórios da bacia do Paraíba do Sul, base diária e horária.</li>
      <li>Sedec/MIDR — Atlas Digital de Desastres (S2iD), recorte municipal 2006–2024.</li>
      <li>NOAA/CPC — Oceanic Niño Index desde 1950. CETESB — qualidade do ar. INPE/BDQueimadas — focos de calor.</li>
      <li>MapBiomas Coleção 11 — cobertura e uso da terra 1985–2025. IBGE — setores censitários 2022, população e PIB. SEADE — IPVS 2022.</li>
      <li>FBDS — hidrografia, nascentes, APP e uso do solo. IPT/CPRM 2015 — carta de suscetibilidade a inundação, enxurrada e movimento de massa (1:50.000).</li>
      <li>Open-Meteo — ERA5 (reanálise) e previsão ao vivo, atribuição CC BY 4.0. Base cartográfica © OpenStreetMap; imagem de satélite Esri.</li>
    </ul></div>
    <h2>Limitações conhecidas</h2>
    <div class="card-obs"><ul class="mb-0">
      <li>Não há estação meteorológica pública no município; temperatura, umidade e vento são de reanálise (ERA5) ou previsão.</li>
      <li>Ribeirões Guaratinguetá, São Gonçalo e Lemes não têm estação fluviométrica pública; Mottas só tem telemetria na barragem, desde mai/2025.</li>
      <li>INMET só expõe avisos ativos e futuros: aviso que nasce e expira entre coletas pode escapar. Histórico abr–out/2026 é amostra.</li>
      <li>Previsão histórica de INMET/CPTEC não é publicada; o arquivo de previsões guardadas começa em dez/2026.</li>
      <li>IPVS por setor ainda não foi baixado em shapefile; aqui ele entra agregado ao município.</li>
      <li>Mancha de alagamento por tempo de retorno, rede de drenagem urbana e histórico interno de pontos de alagamento dependem de arquivos da Prefeitura ainda não incorporados.</li>
    </ul></div>
    <p class="mt-3 text-muted">Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá — Prefeitura de Guaratinguetá,
    Secretaria de Obras e Serviços Municipais. Autor: Cristoferson Vila Nova Fontes. Licença MIT.
    Os dados têm caráter de subsídio técnico e não substituem alertas oficiais da Defesa Civil/CEMADEN nem vistoria de engenharia em campo.</p>`;
}

/* ================= MAPAS ================= */
const BASES = () => ({
  'OpenStreetMap': L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    {maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}),
  'Satélite (Esri)': L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    {maxZoom: 19, attribution: 'Esri, Maxar, Earthstar Geographics'})
});
function novoMapa(id) {
  const bases = BASES();
  const mapa = L.map(id, {preferCanvas: true}).setView([-22.8167, -45.1928], 11);
  bases['OpenStreetMap'].addTo(mapa);
  L.control.layers(bases, null, {position: 'topright'}).addTo(mapa);
  L.control.scale({imperial: false}).addTo(mapa);
  return mapa;
}
const ESTACOES = [
  {nome: 'ANA 58204000 — Paraíba do Sul (chuva, nível, vazão)', lat: -22.8167, lon: -45.1928, tipo: 'ANA'},
  {nome: 'CEMADEN — Parque Santa Luzia', lat: null, lon: null, tipo: 'CEMADEN', chave: 'Parque Santa Luzia'},
  {nome: 'CEMADEN — Jardim Esperança', lat: null, lon: null, tipo: 'CEMADEN', chave: 'Jardim Esperança'},
  {nome: 'CEMADEN — Jardim São Benedito', lat: null, lon: null, tipo: 'CEMADEN', chave: 'Jardim São Benedito'},
  {nome: 'CETESB — qualidade do ar (Av. Dr. Ariberto Pereira da Cunha, 333)', lat: -22.7945, lon: -45.1969, tipo: 'CETESB'}
];
async function paginaMapas() {
  const [cem, planos] = await Promise.all(['cemaden', 'planos'].map(dados));
  const camadasDef = [
    {id: 'limite', nome: 'Limite municipal', arquivo: 'data/geografia/limite.geojson', ligada: true,
     desc: 'IBGE, API de malhas municipais.', estilo: {color: '#0d3b4c', weight: 2, fillOpacity: 0.03},
     legenda: [['Limite', '#0d3b4c']]},
    {id: 'rios', nome: "Cursos d'água", arquivo: null, ligada: true,
     desc: "FBDS: rios duplos (polígonos) e trechos simples a partir de 0,2 km, propriedades preservadas.",
     legenda: [["Curso d'água", '#14607a']]},
    {id: 'setores', nome: 'Setores censitários (moradores)', arquivo: 'data/geografia/setores.geojson', ligada: false,
     desc: 'IBGE, Censo 2022: 236 setores, moradores e domicílios por setor.',
     legenda: [['Até 200', '#fee8c8'], ['200–600', '#fdbb84'], ['600–1.200', '#fc8d59'], ['> 1.200', '#d7301f']]},
    {id: 'app', nome: 'Áreas de Preservação Permanente', arquivo: 'data/geografia/app.geojson', ligada: false,
     desc: 'FBDS: polígonos de APP a partir de 2 ha, com largura legal e área.',
     legenda: [['APP', '#1e7a34']]},
    {id: 'nascentes', nome: 'Nascentes', arquivo: 'data/geografia/nascentes.geojson', ligada: false,
     desc: 'FBDS: 4.995 nascentes mapeadas.', legenda: [['Nascente', '#2b8cbe']]},
    {id: 'susc-inund', nome: 'Suscetibilidade a inundação (IPT/CPRM)', arquivo: 'data/geografia/suscetibilidade-inundacao.geojson', ligada: false,
     desc: 'Carta de Suscetibilidade IPT/CPRM 2015, 1:50.000: classes baixa, média e alta.',
     legenda: [['Baixa', '#fee08b'], ['Média', '#fdae61'], ['Alta', '#d73027']]},
    {id: 'susc-mov', nome: 'Suscetibilidade a movimento de massa (IPT/CPRM)', arquivo: 'data/geografia/suscetibilidade-movimento.geojson', ligada: false,
     desc: 'Carta de Suscetibilidade IPT/CPRM 2015, 1:50.000.',
     legenda: [['Baixa', '#fee08b'], ['Média', '#fdae61'], ['Alta', '#d73027']]},
    {id: 'susc-enx', nome: 'Suscetibilidade a enxurrada (IPT/CPRM)', arquivo: 'data/geografia/suscetibilidade-enxurradas.geojson', ligada: false,
     desc: 'Carta de Suscetibilidade IPT/CPRM 2015, 1:50.000.',
     legenda: [['Baixa', '#fee08b'], ['Média', '#fdae61'], ['Alta', '#d73027']]},
    {id: 'tamandare', nome: 'PLANCON Tamandaré — trechos de risco', arquivo: null, ligada: false,
     desc: "Defesa Civil, 2025: 4 trechos de risco, ponto de encontro e abrigo, geocodificados por rua (OpenStreetMap), não shapefile oficial.",
     legenda: [['Risco muito alto', '#b3261e'], ['Risco alto', '#d35400'], ['Ponto de encontro', '#1e7a34'], ['Abrigo', '#14607a']]}
  ];
  $('#conteudo').innerHTML = `
    <h1>Mapas temáticos</h1>
    <p class="subtitulo">Base OpenStreetMap ou satélite Esri, sem chave. Camadas carregam sob demanda; clique numa feição para ver os atributos.
    Busca por coordenada ou nome de estação; medição de distância por cliques.</p>
    <div class="row g-3">
      <div class="col-lg-3"><div class="card-obs">
        <div class="rotulo">Camadas</div>
        ${camadasDef.map(c => `<div class="camada"><div class="form-check form-switch">
          <input class="form-check-input camada-toggle" type="checkbox" id="cam-${c.id}" data-camada="${c.id}" ${c.ligada ? 'checked' : ''}>
          <label class="form-check-label fw-semibold" for="cam-${c.id}">${esc(c.nome)}</label></div>
          <div class="desc">${esc(c.desc)}</div></div>`).join('')}
        <div class="camada"><div class="form-check form-switch">
          <input class="form-check-input" type="checkbox" id="cam-estacoes" checked>
          <label class="form-check-label fw-semibold" for="cam-estacoes">Estações de monitoramento</label></div>
          <div class="desc">ANA, CEMADEN e CETESB com coordenada conhecida.</div></div>
        <div class="rotulo mt-3">Legenda</div><div id="legenda"></div>
        <div class="rotulo mt-3">Buscar</div>
        <div class="input-group input-group-sm"><input id="busca" class="form-control" placeholder="lat, lon ou estação">
        <button class="btn btn-outline-primary" id="btn-busca">Ir</button></div>
        <div class="rotulo mt-3">Medir distância</div>
        <button class="btn btn-sm btn-outline-secondary" id="btn-medir">Ativar medição</button>
        <div id="medida" class="leitura"></div>
        <div class="mt-3"><button class="btn btn-sm btn-outline-primary" id="btn-enquadrar">Enquadrar município</button></div>
        <div id="mapa-erro" class="text-danger small mt-2"></div>
      </div></div>
      <div class="col-lg-9"><div id="mapa" class="mapa"></div></div>
    </div>`;
  const mapa = novoMapa('mapa');
  const ativas = {};
  const corClasse = c => ({'Baixa': '#fee08b', 'Media': '#fdae61', 'Média': '#fdae61', 'Alta': '#d73027'}[c] || '#999');
  const estiloSetor = f => { const m = f.properties.moradores || 0;
    return {color: '#8a5a00', weight: .5, fillOpacity: .55,
      fillColor: m > 1200 ? '#d7301f' : m > 600 ? '#fc8d59' : m > 200 ? '#fdbb84' : '#fee8c8'}; };
  function popupProps(f) {
    const div = document.createElement('div');
    const titulo = document.createElement('strong');
    titulo.textContent = f.properties.nome || f.properties.HIDRO || f.properties.Classe || f.properties.setor || 'Feição';
    div.appendChild(titulo);
    for (const [k, v] of Object.entries(f.properties)) {
      const linhaEl = document.createElement('div');
      linhaEl.textContent = `${k}: ${v}`;
      div.appendChild(linhaEl);
    }
    return div;
  }
  async function carregar(def) {
    if (ativas[def.id]) { ativas[def.id].addTo(mapa); return; }
    try {
      let camada;
      if (def.id === 'tamandare') {
        const t = planos.tamandare;
        camada = L.layerGroup([
          ...t.trechos.map(x => L.circleMarker([x.lat, x.lon],
            {radius: 11, color: x.classe.includes('muito') ? '#b3261e' : '#d35400', weight: 2,
             fillColor: x.classe.includes('muito') ? '#b3261e' : '#d35400', fillOpacity: .45})
            .bindPopup(`<strong>${esc(x.local)}</strong><br>${esc(x.classe)} · ${esc(x.residencias)} residências (PLANCON, p.${x.pagina})` +
              `<br>Rotas de fuga: ${esc(x.rotas.join('; '))}${x.nota ? '<br>' + esc(x.nota) : ''}` +
              `<br>${esc(t.historico)}<br><em>Geocodificação por rua (OpenStreetMap), não shapefile oficial.</em>`)),
          L.marker([t.ponto_encontro.lat, t.ponto_encontro.lon]).bindPopup(
            `<strong>Ponto de encontro</strong><br>${esc(t.ponto_encontro.local)} (PLANCON, p.${t.ponto_encontro.pagina})<br>${esc(t.ponto_encontro.nota)}`),
          L.marker([t.abrigo.lat, t.abrigo.lon]).bindPopup(
            `<strong>Abrigo</strong><br>${esc(t.abrigo.local)} (PLANCON, p.${t.abrigo.pagina})<br>${esc(t.abrigo.nota)}`)]);
      } else if (def.id === 'rios') {
        const [duplos, simples] = await Promise.all([
          buscarJSON('data/geografia/rios-duplos.geojson'), buscarJSON('data/geografia/rios-simples.geojson')]);
        camada = L.layerGroup([
          L.geoJSON(duplos, {style: {color: '#14607a', weight: 1, fillColor: '#5b9bb5', fillOpacity: .7},
            onEachFeature: (f, l) => l.bindPopup(popupProps(f))}),
          L.geoJSON(simples, {style: f => ({color: '#14607a', weight: (f.properties.COMP_KM || 0) > 2 ? 1.6 : .8, opacity: .85}),
            onEachFeature: (f, l) => l.bindPopup(popupProps(f))})]);
      } else {
        const geo = await buscarJSON(def.arquivo);
        const opcoes = {onEachFeature: (f, l) => l.bindPopup(popupProps(f))};
        if (def.id === 'setores') opcoes.style = estiloSetor;
        else if (def.id.startsWith('susc')) opcoes.style = f => ({color: '#666', weight: .4, fillOpacity: .55, fillColor: corClasse(f.properties.Classe)});
        else if (def.id === 'app') opcoes.style = {color: '#1e7a34', weight: .5, fillColor: '#1e7a34', fillOpacity: .3};
        else if (def.id === 'nascentes') opcoes.pointToLayer = (f, ll) => L.circleMarker(ll, {radius: 2.5, color: '#2b8cbe', fillOpacity: .8});
        else opcoes.style = def.estilo;
        camada = L.geoJSON(geo, opcoes);
      }
      ativas[def.id] = camada; camada.addTo(mapa);
    } catch (e) {
      $('#mapa-erro').textContent = `Falha ao carregar ${def.nome}: ${e.message}`;
    }
  }
  function legenda() {
    const itens = [];
    for (const def of camadasDef) if ($('#cam-' + def.id).checked) itens.push(...def.legenda);
    $('#legenda').innerHTML = itens.map(([nome, cor]) =>
      `<div class="legenda-item"><span class="legenda-cor" style="background:${cor}"></span>${esc(nome)}</div>`).join('') || '<div class="leitura">Nenhuma camada ligada.</div>';
  }
  for (const def of camadasDef) {
    $('#cam-' + def.id).addEventListener('change', ev => {
      if (ev.target.checked) carregar(def);
      else if (ativas[def.id]) mapa.removeLayer(ativas[def.id]);
      legenda();
    });
    if (def.ligada) carregar(def);
  }
  legenda();
  const grupoEstacoes = L.layerGroup();
  const [chuvaE, riosE, climaE] = await Promise.all([dados('chuva'), dados('rios'), dados('clima')]);
  for (const e of ESTACOES) {
    const coord = e.chave ? cem.coordenadas[e.chave] : [e.lat, e.lon];
    if (!coord || coord[0] === null) continue;
    let detalhe = '';
    if (e.tipo === 'CEMADEN') {
      const a = cem.acumulados_atuais.find(x => x.nome_estacao === e.chave);
      const serie = (cem.estacoes[e.chave] || {}).serie_diaria || []; const hist = serie.filter(x => x[0].startsWith('2026')).reduce((t,x)=>({total_mm:t.total_mm+(x[1]||0),leituras:t.leituras+(x[2]||0)}),{total_mm:0,leituras:0});
      detalhe = a ? `<br>Último valor: ${nf(a.ultimo_valor)} mm (${esc(a.data_hora_ultimo_valor)})
        <br>Acumulado 12h: ${nf(a.acc_12h)} mm · 24h: ${nf(a.acc_24h)} mm · 48h: ${nf(a.acc_48h)} mm
        <br>72h: ${nf(a.acc_72h)} mm · 96h: ${nf(a.acc_96h)} mm
        ${hist.leituras ? `<br>2026 (jan–nov): ${nf(hist.total_mm, 0)} mm em ${ni(hist.leituras)} leituras` : ''}
        <br><a href="chuva.html">Série histórica e cobertura</a>` : '';
    } else if (e.tipo === 'ANA') {
      const a = chuvaE.atual, p = riosE.paraiba;
      detalhe = `<br>Chuva em ${dataBR(a.data)}: ${nf(a.ultimo_dia_mm)} mm
        <br>Acumulado do mês: ${nf(a.mes.total_mm)} mm (${nf(a.mes.pct_normal, 0)}% da normal)
        <br>Acumulado de 2026: ${nf(a.ano.total_mm, 0)} mm (${nf(a.pct_normal_anual, 0)}% da normal anual)
        <br>Nível do Paraíba: ${nf(p.atual.nivel_medio / 100, 2)} m · vazão ${nf(p.atual.vazao_media, 0)} m³/s (${dataBR(p.atual.data)})
        <br>Percentil do nível na série: ${nf(p.nivel_percentil_geral, 0)}
        <br><a href="chuva.html">Chuva</a> · <a href="rios.html">Rios e represas</a>`;
    } else if (e.tipo === 'CETESB') {
      const q = climaE.qualidade_ar[climaE.qualidade_ar.length - 1];
      detalhe = q ? `<br>Índice de qualidade do ar: ${ni(q.indice)} (${esc(q.poluente)})
        <br>Boletim de ${esc(q.data_hora)}; mede MP10, NO, NO₂, O₃ e meteorologia.
        <br>Estação no campus da UNESP/FEG, desde 2017.` : '';
    }
    L.marker(coord).bindPopup(`<strong>${esc(e.nome)}</strong>${detalhe}`).addTo(grupoEstacoes);
  }
  grupoEstacoes.addTo(mapa);
  $('#cam-estacoes').addEventListener('change', ev =>
    ev.target.checked ? grupoEstacoes.addTo(mapa) : mapa.removeLayer(grupoEstacoes));
  $('#btn-enquadrar').addEventListener('click', () => mapa.setView([-22.8167, -45.1928], 11));
  $('#btn-busca').addEventListener('click', () => {
    const txt = $('#busca').value.trim();
    const m = txt.match(/(-?\d+[.,]\d+)\s*,\s*(-?\d+[.,]\d+)/);
    if (m) { mapa.setView([parseFloat(m[1].replace(',', '.')), parseFloat(m[2].replace(',', '.'))], 14); return; }
    const est = ESTACOES.find(e => e.nome.toLowerCase().includes(txt.toLowerCase()));
    if (est) { const coord = est.chave ? cem.coordenadas[est.chave] : [est.lat, est.lon];
      if (coord) mapa.setView(coord, 14); }
  });
  let medindo = false, pontos = [], linhaMedida = null;
  $('#btn-medir').addEventListener('click', () => {
    medindo = !medindo; pontos = [];
    if (linhaMedida) { mapa.removeLayer(linhaMedida); linhaMedida = null; }
    $('#medida').textContent = medindo ? 'Clique em dois pontos do mapa.' : '';
    $('#btn-medir').textContent = medindo ? 'Desativar medição' : 'Ativar medição';
  });
  mapa.on('click', ev => {
    if (!medindo) return;
    pontos.push(ev.latlng);
    if (pontos.length === 2) {
      const dist = mapa.distance(pontos[0], pontos[1]);
      linhaMedida = L.polyline(pontos, {color: '#b3261e'}).addTo(mapa);
      $('#medida').textContent = `Distância: ${dist >= 1000 ? nf(dist / 1000, 2) + ' km' : nf(dist, 0) + ' m'}.`;
      pontos = [];
    }
  });
}

/* ================= SIMULAÇÃO (triagem) ================= */
async function paginaSimulacao() {
  const [setores, terr] = await Promise.all([buscarJSON('data/geografia/setores.geojson'), dados('territorio')]);
  const ipvsAlta = terr.ipvs_2022.filter(g => g.grupo.includes('Alta')).reduce((s, g) => s + g.n_pessoas, 0);
  const ipvsTotal = terr.ipvs_2022.reduce((s, g) => s + g.n_pessoas, 0);
  $('#conteudo').innerHTML = `
    <h1>Simulação de exposição — quem mora perto da água?</h1>
    <p class="subtitulo">Esta página responde, de forma aproximada: <strong>se a água subir, quanta gente mora perto o bastante
    de um rio ou córrego para merecer atenção primeiro?</strong> Não é previsão de enchente e não diz que uma casa específica vai alagar.</p>
    <div class="card-obs mb-3"><div class="rotulo"><i class="bi bi-question-circle"></i> Como ler este mapa, em 30 segundos</div>
      <div class="row g-3 leitura">
        <div class="col-md-4"><strong><span style="color:#d73027">■</span> Vermelho:</strong> bairros e áreas (setores do Censo 2022)
        cujo centro fica dentro da distância escolhida de um curso d’água. É a faixa de atenção.</div>
        <div class="col-md-4"><strong><span style="color:#8aa0ab">■</span> Cinza:</strong> áreas mais afastadas da água nesta simulação.
        Não significa risco zero: enxurrada e boca de lobo entupida alagam longe de rio também.</div>
        <div class="col-md-4"><strong>O número grande</strong> é quantas pessoas moram nos setores vermelhos. É um <strong>teto</strong>:
        setor grande entra inteiro, mesmo com casas longe da margem. Serve para priorizar vistoria, não para contar atingidos.</div>
      </div>
      <p class="leitura mb-0 mt-2"><strong>Exemplo:</strong> em “Cheia do Paraíba (250 m)”, pintamos de vermelho todo setor cujo centro está
      a até 250 metros de um curso d’água — mais ou menos dois quarteirões e meio. Arraste o controle e veja a faixa crescer:
      quanto maior a distância, mais gente entra, porque a faixa fica mais larga, não porque a água tenha subido.</p>
    </div>
    <div class="alert alert-warning"><strong>Isto é triagem, não previsão.</strong> A distância é medida do centro do setor ao curso d’água
    mais próximo (hidrografia FBDS), sem modelo de como a água escoa, sem altura do terreno rua a rua e sem a rede de drenagem da cidade.
    Alerta oficial é da Defesa Civil (199) e do CEMADEN.</div>
    <div class="row g-3">
      <div class="col-lg-3"><div class="card-obs">
        <div class="rotulo">Cenário — faixa de proximidade ao rio: <span id="faixa-valor">250 m</span></div>
        <input type="range" class="form-range" id="faixa" min="50" max="1000" step="50" value="250">
        <div class="leitura small">Escolha uma situação para pensar, ou arraste o controle:</div>
        <div class="d-grid gap-2 mt-2">
          <button class="btn btn-outline-primary btn-sm cenario" data-faixa="150" data-nome="Chuva forte local"
            data-explica="Pancada forte na cidade: córregos pequenos sobem rápido e quem está colado na margem sente primeiro. Faixa estreita, de 150 m.">
            <i class="bi bi-cloud-rain-heavy"></i> Chuva forte local (150 m)</button>
          <button class="btn btn-outline-primary btn-sm cenario" data-faixa="250" data-nome="Cheia do Paraíba"
            data-explica="Rio grande cheio depois de dias de chuva na bacia: a água ocupa a várzea e avança sobre as áreas baixas perto da margem. Faixa de 250 m.">
            <i class="bi bi-tsunami"></i> Cheia do Paraíba (250 m)</button>
          <button class="btn btn-outline-primary btn-sm cenario" data-faixa="500" data-nome="Liberação grande de montante"
            data-explica="Represas acima da cidade soltando muita água de uma vez, somada à chuva local: o rio sobe por mais tempo e alcança áreas mais afastadas. Faixa larga, de 500 m, para dimensionar o pior caso de planejamento.">
            <i class="bi bi-droplet-half"></i> Liberação grande de montante (500 m)</button>
        </div>
        <div id="sim-explica" class="leitura mt-2"></div>
        <div id="sim-resultado" class="mt-3"></div>
        <div class="leitura">Referência social: ${ni(ipvsAlta)} pessoas (${nf(100 * ipvsAlta / ipvsTotal)}%) vivem em alta/muito alta
        vulnerabilidade (IPVS 2022). O IPVS por setor ainda não foi incorporado; a interseção fina exposição × vulnerabilidade é a próxima camada.</div>
        ${fonte(terr.meta)}
      </div></div>
      <div class="col-lg-9"><div id="mapa" class="mapa mapa-menor"></div></div>
    </div>`;
  const mapa = novoMapa('mapa');
  buscarJSON('data/geografia/rios-duplos.geojson').then(g =>
    L.geoJSON(g, {style: {color: '#14607a', weight: 1, fillColor: '#5b9bb5', fillOpacity: .7}}).addTo(mapa));
  let camada = null;
  function desenhar(faixa) {
    if (camada) mapa.removeLayer(camada);
    let pop = 0, dom = 0, n = 0;
    camada = L.geoJSON(setores, {style: f => {
        const dentro = (f.properties.dist_rio_m ?? 99999) <= faixa;
        if (dentro) { pop += f.properties.moradores || 0; dom += f.properties.domicilios || 0; n++; }
        return {color: '#666', weight: .4, fillOpacity: dentro ? .55 : .06, fillColor: dentro ? '#d73027' : '#8aa0ab'};
      },
      onEachFeature: (f, l) => l.bindPopup(
        `Setor ${f.properties.setor}: ${ni(f.properties.moradores)} moradores, ${ni(f.properties.domicilios)} domicílios, centroide a ${ni(f.properties.dist_rio_m)} m do curso d’água.`)});
    camada.addTo(mapa);
    const totalPop = setores.features.reduce((s, f) => s + (f.properties.moradores || 0), 0);
    $('#sim-resultado').innerHTML = `
      <div class="rotulo"><i class="bi bi-people"></i> Pessoas na faixa de atenção (${faixa} m da água)</div>
      <div class="valor">${ni(pop)}</div>
      <div class="leitura">Isso é <strong>${nf(100 * pop / totalPop)}% da população</strong> do município (Censo 2022), em
      ${ni(dom)} domicílios e ${n} setores pintados de vermelho.</div>
      <div class="leitura"><strong>O que este número é:</strong> um teto de exposição para planejar vistoria, rota de fuga e
      comunicação preventiva. <strong>O que ele não é:</strong> previsão de quantas pessoas serão atingidas. Setor grande de área
      rural entra inteiro mesmo com a ocupação longe do rio, e casa em ponto alto dentro da faixa pode nunca alagar.</div>
      <div class="leitura">Clique num setor vermelho no mapa para ver moradores, domicílios e a distância do centro dele até a água.</div>`;
  }
  const explica = txt => { $('#sim-explica').innerHTML = txt ? `<i class="bi bi-lightbulb"></i> ${esc(txt)}` : ''; };
  desenhar(250);
  explica('Cheia do Paraíba: rio grande cheio depois de dias de chuva na bacia; a água ocupa a várzea perto da margem. Faixa de 250 m.');
  $('#faixa').addEventListener('input', ev => { $('#faixa-valor').textContent = ev.target.value + ' m';
    explica(`Faixa de ${ev.target.value} m: todo setor cujo centro está a até ${ev.target.value} metros de um curso d’água fica vermelho. ` +
      'Faixa maior pinta mais área e soma mais gente, porque a faixa alargou — não porque a água subiu.');
    desenhar(+ev.target.value); });
  document.querySelectorAll('.cenario').forEach(b => b.addEventListener('click', () => {
    $('#faixa').value = b.dataset.faixa; $('#faixa-valor').textContent = b.dataset.faixa + ' m';
    explica(`${b.dataset.nome}: ${b.dataset.explica}`); desenhar(+b.dataset.faixa);
  }));
}

/* ================= RELATÓRIOS ================= */
const REFERENCIAS = [
  'AGÊNCIA NACIONAL DE ÁGUAS E SANEAMENTO BÁSICO. Telemetria das estações 58204000 e 58212150. Disponível em: https://www.snirh.gov.br/hidroweb/. Acesso em: {data}.',
  'CENTRO NACIONAL DE MONITORAMENTO E ALERTAS DE DESASTRES NATURAIS. Pluviômetros automáticos e alertas. Disponível em: https://www.gov.br/cemaden/pt-br. Acesso em: {data}.',
  'CLIMATE-DATA.ORG. Clima de Guaratinguetá: normais 1991–2021. Disponível em: https://pt.climate-data.org/america-do-sul/brasil/sao-paulo/guaratingueta-3088/. Acesso em: {data}.',
  'INSTITUTO NACIONAL DE METEOROLOGIA. Avisos meteorológicos ativos e previsão municipal. Disponível em: https://apiprevmet3.inmet.gov.br/avisos/ativos. Acesso em: {data}.',
  'OPERADOR NACIONAL DO SISTEMA ELÉTRICO. Dados abertos hidrológicos dos reservatórios. Disponível em: https://dados.ons.org.br/. Acesso em: {data}.',
  'SECRETARIA NACIONAL DE PROTEÇÃO E DEFESA CIVIL. Atlas Digital de Desastres no Brasil. Disponível em: https://atlasdigital.mdr.gov.br/. Acesso em: {data}.',
  'SP ÁGUAS. Sistema Integrado de Bacias Hidrográficas (SIBH). Disponível em: https://cth.daee.sp.gov.br/sibh/. Acesso em: {data}.',
  'OPEN-METEO. Weather Forecast API e ERA5 Archive (CC BY 4.0). Disponível em: https://open-meteo.com/. Acesso em: {data}.'
];
function dataABNT(hoje = new Date()) {
  const meses = ['jan.', 'fev.', 'mar.', 'abr.', 'maio', 'jun.', 'jul.', 'ago.', 'set.', 'out.', 'nov.', 'dez.'];
  // ABNT NBR 6023: mês abreviado com ponto, exceto maio, que se escreve por extenso.
  return `${hoje.getDate()} ${meses[hoje.getMonth()]} ${hoje.getFullYear()}`;
}
async function paginaRelatorios() {
  const [chuva, rios, reserv, alertas, clima, terr, cem] = await Promise.all(
    ['chuva', 'rios', 'reservatorios', 'alertas', 'clima', 'territorio', 'cemaden'].map(dados));
  const a = chuva.atual, par = rios.paraiba, mot = rios.sibh['2D-067'];
  const carimbo = () => `<div class="carimbo">Emitido em ${new Date().toLocaleString('pt-BR')} |
    Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá — Prefeitura de Guaratinguetá,
    Secretaria de Obras e Serviços Municipais | Dados tratados pelo motor analítico local (sem IA externa).
    Subsídio técnico: não substitui alertas oficiais da Defesa Civil/CEMADEN nem vistoria de engenharia em campo.</div>`;
  const refs = () => `<h2>Referências</h2><ul>${REFERENCIAS.map(r => `<li>${esc(r.replace('{data}', dataABNT()))}</li>`).join('')}</ul>`;
  const aptidao = () => {
    const acc72 = a.acumulados['3d'].total_mm, vig = alertas.inmet_vigentes;
    const grave = vig.some(v => v.severidade === 'Grande Perigo' || v.severidade === 'Perigo');
    if (grave || acc72 >= 50) return ['Restrita', 'Aviso de Perigo/Grande Perigo vigente ou acumulado de 72 h ≥ 50 mm: suspender frente sensível a chuva, priorizar drenagem, contenção e resposta.'];
    if (acc72 >= 25 || vig.length) return ['Condicionada', 'Chuva recente relevante ou aviso vigente: serviço sensível só com janela confirmada e contingência; reforçar limpeza de boca de lobo nos trechos críticos.'];
    return ['Liberada com monitoramento', 'Sem aviso grave e acumulado de 72 h baixo: frente normal, mantendo leitura diária de rio e pluviômetro.'];
  };
  const tabelaAlertas = () => alertas.inmet_vigentes.length
    ? tabela(['Alerta INMET', 'Severidade', 'Início', 'Fim'],
        alertas.inmet_vigentes.map(v => [`<i class="bi ${iconeAlerta(v.descricao)}"></i> ${esc(v.descricao)}`,
          sevBadge(v.severidade), dataHoraBR(v.inicio), dataHoraBR(v.fim)]))
      + `<p class="small text-muted">Alertas CEMADEN registrados para o município: ${alertas.cemaden_alertas_registrados}.</p>`
    : blocoRel('bi-check-circle', 'Alertas', `Nenhum aviso do INMET vigente no snapshot. Alertas CEMADEN registrados para o município: ${alertas.cemaden_alertas_registrados}.`);
  const tabelaPrevisaoGuardada = () => tabela(['Dia', 'Condição (CPTEC/INPE)', 'Mínima', 'Máxima', 'Resumo INMET (tarde)'],
    clima.previsao_cptec.map(p => { const [ic, desc] = COND_CPTEC[p.condicao] || ['bi-cloud', p.condicao];
      const i = (clima.previsao_inmet || []).find(x => x.data_prevista === p.data_previsao && x.periodo === 'tarde');
      return [`${dataBR(p.data_previsao)}`, `<i class="bi ${ic}"></i> ${esc(desc)}`,
        `${nf(p.minima, 0)} °C`, `${nf(p.maxima, 0)} °C`, i ? esc(i.resumo) : '—']; }));
  const tabelaMottas = () => tabela(['Barragem dos Mottas — SP Águas/SIBH 2D-067', 'Valor'],
    [[`<i class="bi bi-water"></i> Cota média do dia (${dataBR(mot.atual.data)})`, `${nf(mot.atual.valor_convertido, 2)} m`],
     [`<i class="bi bi-arrow-up-circle"></i> Cota máxima do dia`, `${nf(mot.atual.max_convertido, 2)} m`],
     [`<i class="bi bi-exclamation-octagon"></i> Cota de extravasamento`, '582,14 m'],
     [`<i class="bi bi-arrows-expand"></i> Distância até o extravasamento`, `<strong>${nf(mot.distancia_extravasamento_m, 2)} m</strong>`],
     [`<i class="bi bi-bar-chart"></i> Percentil na série`, `${nf(mot.percentil_atual, 0)} (série curta, desde mai/2025; ${mot.atual.leituras} leituras no dia)`]]);
  const relatorios = {
    boletim: () => { const [nivel, texto] = aptidao();
      const clsApt = nivel === 'Restrita' ? 'rel-bloco rel-bloco-vermelho'
        : nivel === 'Condicionada' ? 'rel-bloco rel-bloco-ambar' : 'rel-bloco rel-bloco-verde';
      const icApt = nivel === 'Restrita' ? 'bi-octagon' : nivel === 'Condicionada' ? 'bi-exclamation-triangle' : 'bi-check-circle';
      return `
      <h2>Boletim técnico diário — ${dataBR(a.data)}</h2>
      ${blocoRel('bi-info-circle', 'Como ler este boletim',
        'Cada linha da tabela de situação traz o número medido e, na última coluna, o que ele significa em risco, ' +
        'pelos mesmos limiares dos semáforos da página Guaratinguetá Hoje. Percentil é posição na série histórica: ' +
        'percentil 94 quer dizer que o rio está mais alto que em 94% dos dias medidos desde 2018. Normal é a média ' +
        'climatológica de referência (modelo), não uma promessa para o mês.')}
      ${secaoRel('bi-clipboard-data', 'Situação', tabela(['Indicador', 'Valor', 'Significa risco?'],
        [[`<i class="bi bi-cloud-rain"></i> Chuva do mês (${MESES_L[a.mes.mes - 1]})`, `${nf(a.mes.total_mm)} mm (${nf(a.mes.pct_normal, 0)}% da normal)`,
          seloRisco(a.mes.pct_normal > 180 ? 3 : a.mes.pct_normal > 130 ? 2 : a.mes.pct_normal > 110 ? 1 : 0,
            a.mes.pct_normal > 130 ? 'mês muito acima do normal' : a.mes.pct_normal > 110 ? 'mês acima do normal' : 'mês perto do normal')],
         [`<i class="bi bi-calendar3"></i> Chuva acumulada no ano`, `${nf(a.ano.total_mm)} mm (${nf(a.pct_normal_anual, 0)}% da normal anual modelada); ${a.ano.dias_25mm} dias ≥ 25 mm`,
          seloRisco(a.pct_normal_anual > 130 ? 2 : a.pct_normal_anual > 110 ? 1 : 0,
            a.pct_normal_anual > 110 ? 'ano muito chuvoso: solo saturado, resposta rápida a chuva nova' : 'ano dentro do esperado')],
         [`<i class="bi bi-moisture"></i> Solo — chuva de 30 dias`, `${nf(a.acumulados['30d'].total_mm, 0)} mm em 30 dias (ANA)`,
          seloRisco(a.acumulados['30d'].total_mm > 300 ? 2 : a.acumulados['30d'].total_mm > 200 ? 1 : 0,
            a.acumulados['30d'].total_mm > 300 ? 'solo saturado: enxurrada e encosta merecem atenção' : 'sem saturação crítica')],
         [`<i class="bi bi-tsunami"></i> Rio Paraíba do Sul`, `${nf(par.atual.vazao_media, 0)} m³/s (percentil ${nf(par.vazao_percentil_geral, 0)} da série 2018–2026)`,
          seloRisco(par.vazao_percentil_geral >= 97 ? 3 : par.vazao_percentil_geral >= 90 ? 2 : par.vazao_percentil_geral >= 75 ? 1 : 0,
            par.vazao_percentil_geral >= 90 ? 'rio alto para o histórico: atenção a margens e áreas baixas' : 'rio em condição habitual')],
         [`<i class="bi bi-water"></i> Barragem dos Mottas`, `${nf(mot.atual.valor_convertido, 2)} m, a ${nf(mot.distancia_extravasamento_m, 2)} m do extravasamento`,
          seloRisco(mot.distancia_extravasamento_m < 0.5 ? 3 : mot.distancia_extravasamento_m < 1.5 ? 2 : mot.distancia_extravasamento_m < 3 ? 1 : 0,
            mot.distancia_extravasamento_m < 1.5 ? 'perto do extravasamento: monitoramento contínuo' : 'longe do extravasamento, sem risco imediato')]]))}
      ${secaoRel('bi-cloud-rain-heavy', 'Chuva medida — ANA 58204000',
        tabela(['Janela', 'Chuva ANA (mm)', 'Dias com leitura'],
          [1, 3, 7, 15, 30, 60, 90].map(n => [`${n} dia(s)`, nf(a.acumulados[n + 'd'].total_mm), `${a.acumulados[n + 'd'].dias_com_leitura}/${n}`])))}
      ${secaoRel('bi-droplet-half', 'Pluviômetros CEMADEN',
        tabela(['Pluviômetro CEMADEN', '24 h (mm)', '72 h (mm)', '96 h (mm)'],
          cem.acumulados_atuais.map(e => [esc(e.nome_estacao), nf(e.acc_24h), nf(e.acc_72h), nf(e.acc_96h)])))}
      ${secaoRel('bi-water', 'Barragem dos Mottas', tabelaMottas())}
      ${secaoRel('bi-tsunami', 'Reservatórios da bacia',
        tabela(['Reservatório', 'Volume útil', 'Defluência', 'Vertida'],
          ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'].map(n => { const r = reserv.reservatorios[n].atual;
            return [esc(reserv.reservatorios[n].nome), `${nf(r.volume_util_pct)}%`, `${nf(r.vazao_defluente, 0)} m³/s`, `${nf(r.vazao_vertida, 0)} m³/s`]; })))}
      ${secaoRel('bi-exclamation-triangle', 'Alertas vigentes', tabelaAlertas())}
      ${secaoRel('bi-cloud-sun', 'Previsão guardada no snapshot', tabelaPrevisaoGuardada())}
      ${blocoRel(icApt, `Aptidão operacional: ${nivel}`, esc(texto), clsApt)}
      ${blocoRel('bi-info-circle', 'Limitações',
        `Chuva e rio fechados até ${dataBR(a.data)}; previsão é do snapshot guardado, conferir a emissão corrente antes de decidir. Percentis são da série local, não cota oficial de alerta. Mottas tem série curta, desde mai/2025.`)}
      ${refs()}${carimbo()}`; },
    mensal: () => { const ult = chuva.meses.slice(-12); return `
      <h2>Relatório mensal de precipitação — últimos 12 meses</h2>
      ${blocoRel('bi-info-circle', 'Como ler este relatório',
        'Cada linha é um mês: quanto choveu de verdade na estação ANA, quanto seria o normal daquele mês e a ' +
        'porcentagem entre os dois. Acima de 100% choveu mais que o normal; abaixo, menos. Mês com poucos dias de ' +
        'leitura não é comparável, porque dia sem leitura não é dia sem chuva.')}
      ${secaoRel('bi-calendar3', 'Meses recentes', tabela(['Mês', 'Medido (mm)', 'Normal (mm)', '% da normal', 'Dias c/ leitura', 'Dias com chuva', 'Maior dia (mm)'],
        ult.map(m => [`${MESES_L[m.mes - 1]}/${m.ano}`, nf(m.total_mm), nf(m.normal_mm, 0), nf(m.pct_normal, 0) + '%',
          `${m.dias_com_leitura}/${m.dias_no_mes}`, m.dias_chuva, nf(m.maior_dia_mm)])))}
      <div class="grafico-medio"><canvas id="g-rel-mensal"></canvas></div>
      ${blocoRel('bi-check2-square', 'Conclusão', `Ano corrente em ${nf(a.ano.total_mm)} mm até ${dataBR(a.data)}, ${nf(a.pct_normal_anual, 0)}% da normal anual, com ${a.ano.dias_10mm} dias ≥ 10 mm, ${a.ano.dias_25mm} ≥ 25 mm e ${a.ano.dias_50mm} ≥ 50 mm. A comparação anual válida exclui 2021 e 2022, incompletos na estação.`)}
      ${secaoRel('bi-bar-chart', 'Totais por ano', tabela(['Ano', 'Total (mm)', 'Dias c/ leitura', '≥ 25 mm', 'Maior dia (mm)'],
        chuva.anos.map(x => [x.ano, nf(x.total_mm), x.dias_com_leitura, x.dias_25mm, nf(x.maior_dia_mm)])))}
      ${refs()}${carimbo()}`; },
    evento: () => `
      <h2>Relatório de eventos extremos e desastres</h2>
      ${blocoRel('bi-info-circle', 'Como ler este relatório',
        'Aqui juntamos duas coisas diferentes. Primeiro, os dias de chuva mais forte medidos na estação ANA desde dez/2018. ' +
        'Depois, os desastres que a Prefeitura registrou no Atlas nacional entre 2006 e 2024. Um dia de chuva extrema nem ' +
        'sempre vira desastre registrado, e desastre antigo não tem chuva medida nesta estação: por isso as tabelas são separadas.')}
      ${secaoRel('bi-cloud-rain-heavy', 'Maiores chuvas diárias medidas', tabela(['Data', 'Chuva diária (mm)'], chuva.extremos_diarios.slice(0, 15).map(r => [dataBR(r.data), nf(r.mm)])))}
      ${secaoRel('bi-calendar-range', 'Janelas móveis recordes', tabela(['Janela móvel recorde', 'Total (mm)', 'Período'],
        Object.entries(chuva.janelas_recordes).map(([k, v]) => [k, nf(v.total_mm), `${dataBR(v.inicio)} a ${dataBR(v.fim)}`])))}
      ${secaoRel('bi-exclamation-octagon', 'Desastres registrados no Atlas', tabela(['Data do desastre', 'Tipo', 'Óbitos', 'Desabrigados', 'Desalojados'],
        alertas.atlas.map(r => [dataBR(r.data_iso), esc(r.tipo_desastre), ni(r.obitos), ni(r.desabrigados), ni(r.desalojados)])))}
      ${blocoRel('bi-check2-square', 'Conclusão', 'O risco municipal combina dia extremo isolado (pressão em microdrenagem e enxurrada) com janela longa encharcada (movimento de massa e cheia de várzea). Os dois mecanismos pedem gatilhos diferentes: intensidade de 24 h para o primeiro, acumulado de 30–90 dias para o segundo.')}${refs()}${carimbo()}`,
    ficha: () => {
      const nomeClasse = {'3': 'Floresta', '9': 'Silvicultura (plantio florestal)', '11': 'Área alagável', '12': 'Campo',
        '15': 'Pastagem', '21': 'Mosaico de usos', '24': 'Área urbana', '25': 'Outras áreas não vegetadas',
        '33': 'Rios e lagos', '39': 'Agricultura (soja)', '41': 'Agricultura (outras temporárias)',
        '46': 'Agricultura (café)', '48': 'Agricultura (perene)'};
      const classes = Object.entries(terr.mapbiomas).sort((x, y) => y[1].serie.at(-1)[1] - x[1].serie.at(-1)[1]);
      const areaTotal = classes.reduce((t, [, cl]) => t + cl.serie.at(-1)[1], 0);
      const urbana = terr.mapbiomas['24'].serie, floresta = terr.mapbiomas['3'].serie;
      const pop = terr.contexto_municipal.filter(r => r.populacao_estimada_ibge).at(-1);
      const pib = terr.contexto_municipal.filter(r => r.pib_mil_reais_ibge).at(-1);
      const ipvsTotal = terr.ipvs_2022.reduce((t, g) => t + g.n_pessoas, 0);
      const ipvsDom = terr.ipvs_2022.reduce((t, g) => t + g.n_domicilios, 0);
      const ipvsAlta = terr.ipvs_2022.filter(g => g.grupo.includes('Alta')).reduce((t, g) => t + g.n_pessoas, 0);
      const normalAnual = chuva.normais.reduce((t, n) => t + n.precipitacao_mm, 0);
      const mesMaisChuvoso = chuva.normais.reduce((m, n) => n.precipitacao_mm > m.precipitacao_mm ? n : m, chuva.normais[0]);
      const mesMaisSeco = chuva.normais.reduce((m, n) => n.precipitacao_mm < m.precipitacao_mm ? n : m, chuva.normais[0]);
      return `
      <h2>Ficha territorial do município</h2>
      ${blocoRel('bi-info-circle', 'Como ler esta ficha',
        'É o retrato do município em números: quem mora aqui, como a terra é usada, onde a água corre, quem está mais ' +
        'exposto e o que já aconteceu de desastre. Cada seção traz a fonte e o ano; número antigo não é retrato de hoje. ' +
        'No fim, declaramos o que ainda falta e depende de dados da Prefeitura.')}
      ${secaoRel('bi-people', 'População e economia', tabela(['Indicador', 'Valor', 'Fonte e ano'],
        [[`<i class="bi bi-people"></i> População estimada`, `${ni(pop.populacao_estimada_ibge)} habitantes`, `IBGE, estimativa ${pop.ano}`],
         [`<i class="bi bi-house"></i> Domicílios particulares (base do IPVS)`, ni(ipvsDom), 'IPVS/SEADE 2022'],
         [`<i class="bi bi-geo-alt"></i> Setores censitários`, ni(terr.ipvs_2022.reduce((t, g) => t + g.n_setores, 0)), 'IBGE, Censo 2022 / IPVS 2022'],
         [`<i class="bi bi-cash-coin"></i> PIB municipal`, `R$ ${nf(pib.pib_mil_reais_ibge / 1000, 0)} milhões (preços correntes)`, `IBGE ${pib.ano}`],
         [`<i class="bi bi-graph-up"></i> PIB por habitante (aproximado)`, `R$ ${ni(Math.round(pib.pib_mil_reais_ibge * 1000 / pop.populacao_estimada_ibge))}`,
          `PIB ${pib.ano} ÷ população ${pop.ano}; anos diferentes, só ordem de grandeza`]]))}
      ${secaoRel('bi-heart-pulse', 'Vulnerabilidade social — quem precisa de atenção primeiro',
        tabela(['Grupo IPVS 2022', 'Pessoas', '% da população', 'Domicílios', 'Setores'],
          terr.ipvs_2022.map(g => [esc(g.grupo), ni(g.n_pessoas), nf(100 * g.n_pessoas / ipvsTotal) + '%', ni(g.n_domicilios), g.n_setores]))
        + `<p class="leitura">Alta + muito alta vulnerabilidade: <strong>${ni(ipvsAlta)} pessoas
          (${nf(100 * ipvsAlta / ipvsTotal)}%)</strong>. É o contingente prioritário para cruzar com área de inundação e
          suscetibilidade nos Mapas e na Simulação. O IPVS por setor ainda não foi incorporado ao mapa; aqui ele está
          agregado ao município.</p>`)}
      ${secaoRel('bi-layers', 'Uso da terra — o que cobre o município (MapBiomas)',
        tabela(['Classe', '1985 (ha)', '2025 (ha)', '% do município em 2025', 'Variação 1985–2025'],
          classes.map(([id, cl]) => [esc(nomeClasse[id] || id), ni(cl.serie[0][1]), ni(cl.serie.at(-1)[1]),
            nf(100 * cl.serie.at(-1)[1] / areaTotal) + '%',
            `${cl.serie.at(-1)[1] - cl.serie[0][1] >= 0 ? '+' : ''}${ni(cl.serie.at(-1)[1] - cl.serie[0][1])} ha`]))
        + `<p class="leitura">A área urbana foi de ${ni(urbana[0][1])} ha em ${urbana[0][0]} para ${ni(urbana.at(-1)[1])} ha em
          ${urbana.at(-1)[0]}: mais que dobrou. Floresta se recuperou para ${ni(floresta.at(-1)[1])} ha, mas longe da várzea ocupada.
          Classificação de imagem de satélite, com erro próprio por classe.</p>`)}
      ${secaoRel('bi-water', 'Água e áreas protegidas (FBDS)', tabela(['Indicador', 'Valor', 'O que significa'],
        [[`<i class="bi bi-shield-check"></i> APP total (Área de Preservação Permanente)`, `${ni(terr.fbds.app_total_ha)} ha`,
          'Faixa ao longo de rios e nascentes que a lei manda preservar'],
         [`<i class="bi bi-exclamation-triangle"></i> APP ocupada por uso humano`, `${ni(terr.fbds.app_antropizada_ha)} ha (${nf(100 * terr.fbds.app_antropizada_ha / terr.fbds.app_total_ha, 0)}%)`,
          'Pastagem, agricultura ou cidade dentro da faixa protegida'],
         [`<i class="bi bi-tree"></i> APP com floresta`, `${ni(terr.fbds.app_florestal_ha)} ha`, 'Parte da APP ainda vegetada'],
         [`<i class="bi bi-building"></i> APP edificada`, `${ni(terr.fbds.app_edificada_ha)} ha`,
          'Construção dentro da APP: risco direto em cheia de ribeirão'],
         [`<i class="bi bi-diagram-3"></i> Rede de drenagem mapeada`, `${nf(terr.fbds.rios_simples_km, 0)} km em ${ni(terr.fbds.rios_simples_trechos)} trechos`,
          'Cursos d’água mapeados pela FBDS'],
         [`<i class="bi bi-droplet"></i> Nascentes mapeadas`, ni(terr.fbds.nascentes), 'Pontos onde a água nasce'],
         [`<i class="bi bi-tsunami"></i> Massas d’água`, ni(terr.fbds.massas_dagua), 'Lagos e represas mapeados']]))}
      ${secaoRel('bi-cloud-rain', 'Clima de referência', tabela(['Indicador', 'Valor', 'Fonte'],
        [['Chuva normal de um ano', `${nf(normalAnual, 0)} mm`, 'Climate-Data.org 1991–2021 (modelo)'],
         ['Mês normalmente mais chuvoso', `${MESES_L[mesMaisChuvoso.mes - 1]} (${nf(mesMaisChuvoso.precipitacao_mm, 0)} mm)`, 'Climate-Data.org (modelo)'],
         ['Mês normalmente mais seco', `${MESES_L[mesMaisSeco.mes - 1]} (${nf(mesMaisSeco.precipitacao_mm, 0)} mm)`, 'Climate-Data.org (modelo)'],
         ['Chuva medida no ano corrente', `${nf(a.ano.total_mm, 0)} mm até ${dataBR(a.data)} (${nf(a.pct_normal_anual, 0)}% da normal anual)`, 'ANA 58204000'],
         ['El Niño / La Niña agora', `ONI ${nf(clima.oni_atual.oni, 2)} — ${esc(clima.oni_atual.fase)} (${esc(clima.oni_atual.temporada)}/${clima.oni_atual.ano})`, 'NOAA/CPC']]))}
      ${secaoRel('bi-broadcast', 'Estações que medem o município', tabela(['Estação', 'O que mede', 'Fonte'],
        [['ANA 58204000 — Rio Paraíba do Sul', 'Chuva, nível e vazão, diária desde dez/2018', 'ANA telemetria'],
         ['ANA 58212150 — Rio Piagui', 'Nível e vazão', 'ANA telemetria'],
         ['CEMADEN Parque Santa Luzia, Jardim Esperança e Jardim São Benedito', 'Chuva por bairro, horária', 'CEMADEN'],
         ['SIBH 2D-067 — Barragem dos Mottas', 'Cota da barragem desde mai/2025', 'SP Águas/SIBH'],
         ['SIBH 2D-006 — Rio Comprido', 'Nível do Paraíba, régua independente desde 2015', 'SP Águas/SIBH'],
         ['CETESB — qualidade do ar', 'Índice de qualidade do ar (série curta, desde dez/2026)', 'CETESB'],
         ['Ribeirões Guaratinguetá, São Gonçalo e Lemes', '<strong>Sem estação pública</strong> — ponto cego conhecido', '—']]))}
      ${secaoRel('bi-exclamation-octagon', 'Desastres já registrados (Atlas)',
        tabela(['Tipo de desastre', 'Registros'],
          (alertas.atlas_totais.por_tipo || []).map(t => [esc(t.tipo), t.n]))
        + `<p class="leitura">${alertas.atlas_totais.registros} registros entre 2006 e 2024, com
          ${ni(alertas.atlas_totais.obitos)} óbitos, ${ni(alertas.atlas_totais.desabrigados)} desabrigados e
          ${ni(alertas.atlas_totais.desalojados)} desalojados somados. Registro depende de informe municipal:
          ausência de registro não é ausência de evento.</p>`)}
      ${secaoRel('bi-map', 'Suscetibilidade mapeada (IPT/CPRM 2015)',
        `<p class="leitura">A carta de suscetibilidade do IPT/CPRM, escala 1:50.000, classifica o terreno em baixa, média e alta
        suscetibilidade a <strong>inundação</strong>, <strong>enxurrada</strong> e <strong>movimento de massa</strong> (deslizamento).
        As três camadas estão nos <a href="mapas.html">Mapas temáticos</a>. Suscetibilidade é predisposição do terreno,
        não previsão: área de alta suscetibilidade pode passar anos sem evento, e evento pode ocorrer fora dela.</p>`)}
      ${blocoRel('bi-eye', 'Leitura', 'Urbanização dobrada em quarenta anos sobre APP em grande parte ocupada é o vetor estrutural do risco de alagamento; a recuperação florestal no restante do município não compensa a impermeabilização da várzea ocupada. Some-se o contingente em alta vulnerabilidade e a ausência de estação nos ribeirões urbanos: é aí que monitoramento e obra preventiva rendem mais.')}
      ${blocoRel('bi-clipboard-x', 'O que ainda falta nesta ficha',
        'Dependem de dados internos da Prefeitura e ainda não foram incorporados: cadastro de pontos de alagamento e do ' +
        'plano de contingência (PLANCON), rede de drenagem urbana e bocas de lobo, limites oficiais de bairros, zoneamento ' +
        'e uso do solo municipal, mancha de inundação por tempo de retorno, IPVS por setor no mapa e série pública dos ' +
        'ribeirões Guaratinguetá, São Gonçalo e Lemes. Sem isso, a ficha descreve o município, mas não aponta a rua do risco.',
        'rel-bloco rel-bloco-ambar')}
      ${refs()}${carimbo()}`; },
    reservatorios: () => {
      const montante = ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI'];
      const deflMontante = montante.reduce((t, n) => t + (reserv.reservatorios[n].atual.vazao_defluente || 0), 0);
      const vertMontante = montante.reduce((t, n) => t + (reserv.reservatorios[n].atual.vazao_vertida || 0), 0);
      return `
      <h2>Relatório de reservatórios e defluência</h2>
      ${blocoRel('bi-info-circle', 'Primeiro, em linguagem simples',
        '<strong>Reservatório</strong> é o lago da represa. <strong>Volume útil</strong> é quanto desse lago está cheio da parte ' +
        'que pode ser usada, em porcentagem: 60% quer dizer pouco mais da metade. <strong>Defluência</strong> é a água que a ' +
        'represa solta rio abaixo, somando a que passa pelas turbinas para gerar energia (<strong>turbinada</strong>) e a que ' +
        'passa por cima ou pelas comportas sem gerar energia (<strong>vertida</strong>). <strong>Afluente</strong> é a água que ' +
        'está chegando ao lago. <strong>Montante</strong> é rio acima da cidade: o que sai de lá desce e passa por ' +
        'Guaratinguetá. <strong>Jusante</strong> é rio abaixo: o que sai de lá já passou da cidade e não volta.')}
      ${blocoRel('bi-signpost-split', 'O que isso significa para Guaratinguetá',
        `As represas de montante (Paraibuna, Santa Branca e Jaguari) estão soltando juntas cerca de
        <strong>${nf(deflMontante, 0)} m³/s</strong>${vertMontante > 0 ? `, dos quais ${nf(vertMontante, 0)} m³/s vertidos` : ', sem vertimento no momento'}.
        Essa água leva <strong>3 a 4 dias</strong> para chegar aqui e chega amortecida, misturada com a chuva local e com os
        afluentes (Piagui, Guaratinguetá, Mottas). Na prática: a represa não abre a comporta hoje e alaga a cidade amanhã.
        O que manda no rio aqui é a chuva na bacia perto da cidade; a defluência de montante compõe a vazão de base e só
        vira sinal de atenção quando muda de patamar, por exemplo vertimento grande e sustentado. O Funil fica rio abaixo
        (jusante): a liberação dele não chega a Guaratinguetá e entra na tabela só para completar o eixo do Paraíba.`)}
      ${secaoRel('bi-tsunami', 'Situação atual de cada represa',
        tabela(['Reservatório', 'Onde fica', 'Volume útil (quanto está cheia)', 'Água chegando', 'Água soltada (defluência)', 'Dela, vertida', 'Normal para esta época do ano'],
          ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'].map(n => { const r = reserv.reservatorios[n], u = r.atual;
            return [esc(r.nome), r.montante_de_guaratingueta ? 'rio acima (montante)' : 'rio abaixo (jusante)',
              `${nf(u.volume_util_pct)}%`, `${nf(u.vazao_afluente, 0)} m³/s`, `${nf(u.vazao_defluente, 0)} m³/s`,
              `${nf(u.vazao_vertida, 0)} m³/s`,
              `mediana de ${nf(r.volume_mesmo_dia_anos_anteriores.mediana)}% no mesmo dia dos anos anteriores (n=${r.volume_mesmo_dia_anos_anteriores.n})`]; }))
        + `<p class="leitura">Comparar a coluna do volume com a última coluna mostra se a represa está mais cheia ou mais vazia
          que o habitual para a época. Volume acima de 100% acontece quando a operação passa do volume útil de referência,
          geralmente com vertimento. Dados do ONS, base diária com um dia de atraso; situação em
          ${dataBR(reserv.reservatorios.PARAIBUNA.atual.data)}.</p>`)}
      <div class="grafico-medio"><canvas id="g-rel-vol"></canvas></div>
      <p class="leitura">O gráfico mostra o volume útil mês a mês desde 2015: dá para ver os anos de seca, quando os lagos
      esvaziam, e os de cheia, quando enchem e vertem.</p>
      ${secaoRel('bi-graph-up', 'Parte técnica — a água de montante aparece no rio daqui?',
        `<p class="leitura">Medimos a correlação entre a defluência de montante e a vazão do Paraíba em Guaratinguetá
        alguns dias depois (defasagem). Correlação perto de 1 seria ligação forte; perto de 0, ligação fraca.
        O maior valor aparece com 3 a 4 dias de defasagem, que é o tempo de viagem da água, mas continua fraco:
        a vazão aqui é dominada pela chuva local e pelos afluentes.</p>`
        + tabela(['Defasagem (dias)', 'Correlação defluência × vazão em Guaratinguetá', 'Dias analisados (n)'],
          reserv.correlacao_defluencia_vazao_guaratingueta.map(c => [c.defasagem_dias, nf(c.r, 3), ni(c.n)])))}
      ${blocoRel('bi-check2-square', 'Conclusão', esc(reserv.leitura) +
        ' Para decisão local, o sinal útil é mudança de patamar de defluência ou vertimento em Santa Branca e Jaguari, ' +
        'com chegada em 3–4 dias, somada à previsão de chuva na bacia perto da cidade. Represa cheia sozinha não é alerta; ' +
        'represa vertendo muito, com solo saturado e chuva prevista, é combinação para acompanhar de perto.')}
      ${refs()}${carimbo()}`; }
  };
  $('#conteudo').innerHTML = `
    <h1>Central de relatórios</h1>
    <p class="subtitulo nao-imprimir">Relatórios técnicos gerados dos snapshots, com tabelas, gráfico, conclusão, limitações, referências ABNT e carimbo.
    Imprimir gera o PDF pela caixa do navegador.</p>
    <div class="row g-2 nao-imprimir mb-3">
      <div class="col-md-5"><label class="form-label">Tipo de relatório</label>
        <select id="tipo-relatorio" class="form-select">
          <option value="boletim">Boletim técnico diário</option>
          <option value="mensal">Relatório mensal de precipitação</option>
          <option value="evento">Relatório de eventos extremos e desastres</option>
          <option value="ficha">Ficha territorial do município</option>
          <option value="reservatorios">Reservatórios e defluência</option>
        </select></div>
      <div class="col-md-5"><label class="form-label">Responsável (opcional)</label>
        <input id="responsavel" class="form-control" placeholder="Nome do servidor"></div>
      <div class="col-md-2 d-flex align-items-end gap-2">
        <button class="btn btn-primary" id="btn-imprimir">Imprimir / PDF</button>
        <button class="btn btn-outline-secondary" id="btn-copiar">Copiar texto</button></div>
    </div>
    <div class="relatorio" id="relatorio"></div>`;
  function render() {
    const tipo = $('#tipo-relatorio').value;
    const resp = $('#responsavel').value.trim();
    $('#relatorio').innerHTML = (resp ? `<p class="text-muted">Responsável: ${esc(resp)}</p>` : '') + relatorios[tipo]();
    if (tipo === 'mensal') { const ult = chuva.meses.slice(-12);
      grafico('g-rel-mensal', 'bar', ult.map(m => `${MESES[m.mes - 1]}/${String(m.ano).slice(2)}`),
        [barra('Medido', ult.map(m => m.total_mm), CORES.azul), linha('Normal', ult.map(m => m.normal_mm), CORES.vermelho)], {unidade: 'mm'}); }
    if (tipo === 'reservatorios') {
      const meses = reserv.reservatorios.PARAIBUNA.serie_mensal.slice(-60).map(x => x[0]);
      grafico('g-rel-vol', 'line', meses, ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'].map((n, i) =>
        linha(reserv.reservatorios[n].nome, reserv.reservatorios[n].serie_mensal.slice(-60).map(x => x[1]),
          [CORES.azul, CORES.verde, CORES.ambar, CORES.cinza][i])), {unidade: '%'}); }
  }
  $('#tipo-relatorio').addEventListener('change', render);
  $('#responsavel').addEventListener('input', render);
  $('#btn-imprimir').addEventListener('click', () => window.print());
  $('#btn-copiar').addEventListener('click', async () => {
    await navigator.clipboard.writeText($('#relatorio').innerText);
    $('#btn-copiar').textContent = 'Copiado';
    setTimeout(() => $('#btn-copiar').textContent = 'Copiar texto', 2000);
  });
  render();
}


/* ================= PREVISÃO (topo da página Hoje) ================= */
const WMO = {0:['bi-sun','Céu limpo'],1:['bi-sun','Predominantemente limpo'],2:['bi-cloud-sun','Parcialmente nublado'],
  3:['bi-clouds','Nublado'],45:['bi-cloud-fog','Névoa'],48:['bi-cloud-fog','Névoa com geada'],
  51:['bi-cloud-drizzle','Garoa fraca'],53:['bi-cloud-drizzle','Garoa moderada'],55:['bi-cloud-drizzle','Garoa forte'],
  56:['bi-cloud-drizzle','Garoa gelada fraca'],57:['bi-cloud-drizzle','Garoa gelada forte'],
  61:['bi-cloud-rain','Chuva fraca'],63:['bi-cloud-rain','Chuva moderada'],65:['bi-cloud-rain-heavy','Chuva forte'],
  66:['bi-cloud-rain','Chuva gelada fraca'],67:['bi-cloud-rain-heavy','Chuva gelada forte'],
  71:['bi-cloud-snow','Neve fraca'],73:['bi-cloud-snow','Neve moderada'],75:['bi-cloud-snow','Neve forte'],77:['bi-cloud-snow','Grãos de neve'],
  80:['bi-cloud-rain','Pancadas fracas'],81:['bi-cloud-rain','Pancadas moderadas'],82:['bi-cloud-rain-heavy','Pancadas fortes'],
  85:['bi-cloud-snow','Pancadas de neve fracas'],86:['bi-cloud-snow','Pancadas de neve fortes'],
  95:['bi-cloud-lightning-rain','Trovoada'],96:['bi-cloud-lightning-rain','Trovoada com granizo'],99:['bi-cloud-lightning-rain','Trovoada com granizo forte']};
const DIAS_SEMANA = ['domingo','segunda','terça','quarta','quinta','sexta','sábado'];
function rotuloDia(iso, i) {
  const d = new Date(iso + 'T12:00:00');
  return i === 0 ? 'Hoje' : i === 1 ? 'Amanhã' : DIAS_SEMANA[d.getDay()];
}
const TEMAS_SEM = [['bi-cloud-rain-heavy','Chuva forte'],['bi-water','Alagamento e enxurrada'],
  ['bi-tsunami','Rio Paraíba e Mottas'],['bi-thermometer-sun','Calor']];
function iconesSemaforo(niveis) {
  if (!niveis) return '';
  return `<div class="sem-icones" title="Leitura cruzada do dia">${niveis.map((n, i) =>
    `<span class="sem-icone" style="background:${NIVEIS_SEM[n].cor}" title="${TEMAS_SEM[i][1]}: ${NIVEIS_SEM[n].nome}"><i class="bi ${TEMAS_SEM[i][0]}"></i></span>`).join('')}</div>`;
}
function detalheDia(d, i, niveis) {
  const horas = (d.horas || []).filter(h => +h.hora.slice(0, 2) % 3 === 0);
  return `<div class="prev-detalhe">
    <div class="d-flex flex-wrap align-items-center gap-3">
      <div style="font-size:4rem;line-height:1"><i class="bi ${d.icone}"></i></div>
      <div>
        <div class="fw-bold fs-5 text-capitalize">${rotuloDia(d.data, i)} — ${dataBR(d.data)}</div>
        <div class="fs-6">${esc(d.descricao)}</div>
        <div class="fw-semibold fs-5">${nf(d.tmin, 0)}° / ${nf(d.tmax, 0)} °C</div>
      </div>
      <div class="ms-auto text-end">${iconesSemaforo(niveis)}
        <div class="small text-muted mt-1">chuva · alagamento · rio · calor</div></div>
    </div>
    <div class="row row-cols-2 row-cols-md-3 row-cols-xl-6 g-2 mt-2 text-center">
      ${[['bi-droplet','Chuva prevista', d.chuva == null ? '—' : nf(d.chuva) + ' mm'],
         ['bi-percent','Probabilidade', d.prob == null ? '—' : nf(d.prob, 0) + '%'],
         ['bi-wind','Vento máximo', d.vento == null ? '—' : nf(d.vento, 0) + ' km/h'],
         ['bi-moisture','Umidade média', d.umidade == null ? '—' : nf(d.umidade, 0) + '%'],
         ['bi-sunrise','Nascer do sol', d.nascer || '—'],
         ['bi-sunset','Pôr do sol', d.por || '—']].map(([ic, rot, val]) =>
        `<div class="col"><div class="border rounded p-2 h-100"><div class="small text-muted"><i class="bi ${ic}"></i> ${rot}</div>
         <div class="fw-semibold">${val}</div></div></div>`).join('')}
    </div>
    ${horas.length ? `<div class="table-responsive mt-2"><table class="table table-sm tabela text-center mb-0">
      <thead><tr><th>Hora</th>${horas.map(h => `<th>${h.hora}</th>`).join('')}</tr></thead><tbody>
      <tr><td class="text-start">Condição</td>${horas.map(h => `<td title="${esc(h.descricao)}"><i class="bi ${h.icone}"></i></td>`).join('')}</tr>
      <tr><td class="text-start">Temperatura</td>${horas.map(h => `<td>${nf(h.temp, 0)} °C</td>`).join('')}</tr>
      <tr><td class="text-start">Chuva</td>${horas.map(h => `<td>${nf(h.chuva)} mm</td>`).join('')}</tr>
      <tr><td class="text-start">Probabilidade</td>${horas.map(h => `<td>${h.prob == null ? '—' : nf(h.prob, 0) + '%'}</td>`).join('')}</tr>
      <tr><td class="text-start">Vento</td>${horas.map(h => `<td>${nf(h.vento, 0)} km/h</td>`).join('')}</tr>
      <tr><td class="text-start">Umidade</td>${horas.map(h => `<td>${h.umidade == null ? '—' : nf(h.umidade, 0) + '%'}</td>`).join('')}</tr>
      </tbody></table></div>
      <div class="small text-muted">Previsão por hora, de 3 em 3 horas (modelo Open-Meteo).</div>` : ''}
    ${i > 0 ? '<button class="btn btn-outline-secondary btn-sm mt-2" id="prev-voltar"><i class="bi bi-arrow-left"></i> Voltar para hoje</button>' : ''}
  </div>`;
}
function cardPrevisao(dias, fonteTxt, niveisPorDia) {
  const nv = niveisPorDia || dias.map(() => null);
  return `<div class="card-obs"><div class="rotulo"><i class="bi bi-cloud-sun"></i> Previsão do tempo — hoje e próximos 6 dias</div>
    <div id="previsao-detalhe">${detalheDia(dias[0], 0, nv[0])}</div>
    <div class="small text-muted mt-3 mb-1">Clique num dia para ver a previsão detalhada. Ícones coloridos: leitura cruzada do dia (chuva, alagamento, rio, calor) — legendas abaixo.</div>
    <div class="row row-cols-2 row-cols-md-3 row-cols-xl-6 g-2">
    ${dias.slice(1, 7).map((d, k) => { const i = k + 1; return `<div class="col">
      <button type="button" class="prev-dia text-center border rounded p-2 h-100 w-100" data-dia="${i}" title="Ver previsão detalhada de ${dataBR(d.data)}">
      <div class="fw-semibold small text-capitalize">${rotuloDia(d.data, i)}</div>
      <div class="text-muted small">${dataBR(d.data).slice(0, 5)}</div>
      <div style="font-size:1.9rem;line-height:1.2"><i class="bi ${d.icone}"></i></div>
      <div class="small">${esc(d.descricao)}</div>
      <div class="fw-semibold">${nf(d.tmin, 0)}° / ${nf(d.tmax, 0)} °C</div>
      <div class="small"><i class="bi bi-droplet"></i> ${d.chuva == null ? '—' : nf(d.chuva) + ' mm'}${d.prob == null ? '' : ` (${nf(d.prob, 0)}%)`}</div>
      <div class="small"><i class="bi bi-wind"></i> ${d.vento == null ? '—' : nf(d.vento, 0) + ' km/h'}</div>
      <div class="small"><i class="bi bi-moisture"></i> ${d.umidade == null ? '—' : nf(d.umidade, 0) + '%'}</div>
      ${iconesSemaforo(nv[i])}
      </button></div>`; }).join('')}
    </div>
    <div class="fonte">${fonteTxt} É previsão de modelo, não medição. A leitura cruzada logo abaixo já combina esta previsão com os avisos do INMET, a chuva medida e os rios.</div></div>`;
}
function ligarCardsPrevisao(dias, niveisPorDia) {
  const nv = niveisPorDia || dias.map(() => null);
  const mostrar = i => { const el = document.getElementById('previsao-detalhe');
    if (!el) return; el.innerHTML = detalheDia(dias[i], i, nv[i]);
    const voltar = document.getElementById('prev-voltar');
    if (voltar) voltar.addEventListener('click', () => mostrar(0));
    document.querySelectorAll('.prev-dia').forEach(b =>
      b.classList.toggle('prev-dia-ativo', +b.dataset.dia === i)); };
  document.querySelectorAll('.prev-dia').forEach(b =>
    b.addEventListener('click', () => mostrar(+b.dataset.dia)));
}

/* ===== Leitura cruzada: previsão × INMET × chuva medida × rios =====
   Regras determinísticas e transparentes (limiares também escritos na tela).
   Níveis: 0 verde, 1 amarelo, 2 laranja, 3 vermelho. */
const NIVEIS_SEM = [
  {nome: 'Verde — baixo', cor: '#1e7a34', icone: 'bi-check-circle-fill'},
  {nome: 'Amarelo — atenção', cor: '#b8860b', icone: 'bi-exclamation-circle-fill'},
  {nome: 'Laranja — alto', cor: '#d35400', icone: 'bi-exclamation-triangle-fill'},
  {nome: 'Vermelho — muito alto', cor: '#b3261e', icone: 'bi-exclamation-octagon-fill'}];
const nivelPorLimiares = (v, limiares) => v === null || v === undefined || Number.isNaN(v) ? null
  : limiares.filter(l => v >= l).length;
const sevINMET = s => ({'Perigo Potencial': 1, 'Perigo': 2, 'Grande Perigo': 3}[s] ?? 0);
function avisosPorTema(vig, tema) {
  const re = tema === 'calor' ? /calor/i : /chuva|tempestade|acumulado|vendaval|granizo/i;
  return (vig || []).filter(v => re.test(v.descricao || ''));
}
const maxSev = lista => lista.reduce((m, v) => Math.max(m, sevINMET(v.severidade)), 0);
const fmtAviso = v => `${esc(v.descricao)} (${esc(v.severidade)}), até ${esc(String(v.fim).slice(0, 16).replace('T', ' '))}`;
function cardSemaforo(icone, titulo, nivel, frase, numeros, fonteTxt) {
  const n = NIVEIS_SEM[Math.max(0, Math.min(3, nivel))];
  return `<div class="col"><div class="card-obs semaforo" style="border-top:5px solid ${n.cor}">
    <div class="rotulo"><i class="bi ${icone}"></i> ${esc(titulo)}</div>
    <div class="mt-1"><span class="badge-estagio" style="background:${n.cor}"><i class="bi ${n.icone}"></i> ${n.nome}</span></div>
    <div class="leitura fw-semibold">${frase}</div>
    <div class="leitura">${numeros}</div>
    <div class="fonte">${fonteTxt}</div></div></div>`;
}
function niveisDoDia(d, ctx) {
  const {chuva, cem, alertas, rios} = ctx;
  const a = chuva.atual, par = rios.paraiba, mot = rios.sibh['2D-067'];
  const cobre = v => String(v.inicio).slice(0, 10) <= d.data && String(v.fim).slice(0, 10) >= d.data;
  const vig = (alertas.inmet_vigentes || []).filter(cobre);
  const avChuva = avisosPorTema(vig, 'chuva'), avCalor = avisosPorTema(vig, 'calor');
  let nChuva = nivelPorLimiares(d.chuva, [10, 30, 60]);
  if (nChuva === null) nChuva = /chuva|tempestade|pancada/i.test(d.descricao || '') ? 1 : 0;
  if (d.chuva !== null && d.chuva !== undefined && d.chuva >= 50) nChuva = Math.max(nChuva, 2);
  nChuva = Math.max(nChuva, maxSev(avChuva));
  let nAlag = nChuva;
  if ((a.acumulados['30d'].total_mm > 300 || a.acumulados['15d'].total_mm > 150) && nAlag < 3) nAlag += 1;
  const cem72max = (cem.acumulados_atuais || []).reduce((m, e) => Math.max(m, e.acc_72h ?? 0), 0);
  if (cem72max >= 30 && nAlag < 3) nAlag += 1;
  nAlag = Math.min(3, Math.max(nAlag, maxSev(avChuva)));
  const pctRio = Math.max(par.nivel_percentil_geral ?? 0, par.vazao_percentil_geral ?? 0);
  const distMot = mot.distancia_extravasamento_m;
  const nRio = Math.max(nivelPorLimiares(pctRio, [75, 90, 97]) ?? 0,
    distMot == null ? 0 : distMot < 0.5 ? 3 : distMot < 1.5 ? 2 : distMot < 3 ? 1 : 0);
  const nCalor = Math.max(nivelPorLimiares(d.tmax, [32, 35, 38]) ?? 0, maxSev(avCalor));
  return [nChuva, nAlag, nRio, nCalor];
}
function blocoLeituraCruzada(dias, reserva, ctx) {
  const {chuva, cem, alertas, rios} = ctx;
  const a = chuva.atual, par = rios.paraiba, mot = rios.sibh['2D-067'];
  const vig = alertas.inmet_vigentes || [];
  const avChuva = avisosPorTema(vig, 'chuva'), avCalor = avisosPorTema(vig, 'calor');
  const soma = arr => arr.some(v => v === null || v === undefined) ? null : arr.reduce((s, v) => s + v, 0);
  const chuva48 = soma(dias.slice(0, 2).map(d => d.chuva));
  const chuva72 = soma(dias.slice(0, 3).map(d => d.chuva));
  const prob48 = dias.slice(0, 2).reduce((m, d) => d.prob === null || d.prob === undefined ? m : Math.max(m ?? 0, d.prob), null);
  const maiorDia48 = dias.slice(0, 2).reduce((m, d) => d.chuva === null || d.chuva === undefined ? m : Math.max(m ?? 0, d.chuva), null);
  const tmax48 = dias.slice(0, 2).reduce((m, d) => d.tmax === null || d.tmax === undefined ? m : Math.max(m ?? -99, d.tmax), null);
  const tmax72 = dias.slice(0, 3).reduce((m, d) => d.tmax === null || d.tmax === undefined ? m : Math.max(m ?? -99, d.tmax), null);
  const solo30 = a.acumulados['30d'].total_mm, solo15 = a.acumulados['15d'].total_mm, solo7 = a.acumulados['7d'].total_mm;
  const soloSaturado = solo30 > 300 || solo15 > 150;
  const cemMax = campo => (cem.acumulados_atuais || []).reduce((melhor, e) =>
    e[campo] === null || e[campo] === undefined || (melhor && melhor[campo] >= e[campo]) ? melhor : e, null);
  const cem24 = cemMax('acc_24h'), cem72 = cemMax('acc_72h'), cem96 = cemMax('acc_96h');
  const coletadoCem = (cem.acumulados_atuais[0] || {}).coletado_em;
  const horaDados = `Dados: previsão ${reserva ? 'guardada no snapshot (reserva CPTEC/INPE + INMET)' : 'Open-Meteo consultada agora no navegador'}; ` +
    `avisos e séries do snapshot gerado em ${esc(String((alertas.meta || {}).gerado_em || '').replace('T', ' ').slice(0, 16))}; ` +
    `chuva ANA até ${dataBR(a.data)}${coletadoCem ? `; CEMADEN coletado em ${esc(String(coletadoCem).replace('T', ' ').slice(0, 16))} UTC` : ''}. ` +
    `Confiança da leitura: <strong>${reserva ? 'baixa (previsão reserva, sem mm previstos)' : 'média (previsão de modelo + medições do snapshot)'}</strong>.`;

  // 1) Chuva forte nas próximas 48 h
  let nChuva = nivelPorLimiares(chuva48, [10, 30, 60]);
  if (nChuva === null) nChuva = dias.slice(0, 2).some(d => /chuva|tempestade|pancada/i.test(d.descricao || '')) ? 1 : 0;
  if (maiorDia48 !== null && maiorDia48 >= 50) nChuva = Math.max(nChuva, 2);
  nChuva = Math.max(nChuva, maxSev(avChuva));
  const frasesChuva = ['Sem chuva forte prevista nas próximas 48 h; rotina normal.',
    'Chuva moderada possível: acompanhar a atualização e evitar obra em vala/córrego sem checar o céu.',
    'Chuva forte prevista: preparar equipes e drenagem, evitar intervenções em encosta e margem de córrego.',
    'Chuva muito forte prevista: atenção máxima, prontidão de Defesa Civil e obras, evitar áreas de risco.'];
  const numChuva = chuva48 === null
    ? `Reserva sem mm previstos; condição de hoje/amanhã: ${dias.slice(0, 2).map(d => esc(d.descricao)).join(' / ') || '—'}.`
    : `Previstos <strong>${nf(chuva48)} mm em 48 h</strong> (hoje ${nf(dias[0]?.chuva)} mm + amanhã ${nf(dias[1]?.chuva)} mm` +
      `${prob48 !== null ? `, probabilidade máxima ${nf(prob48, 0)}%` : ''}); em 72 h, ${nf(chuva72)} mm.`;
  const fonteChuva = `Fonte: ${reserva ? 'CPTEC/INPE + INMET (reserva)' : 'Open-Meteo (modelo)'}` +
    (avChuva.length ? `; aviso INMET vigente eleva o nível: ${avChuva.map(fmtAviso).join('; ')}.` : '; sem aviso INMET de chuva/tempestade vigente no snapshot.');

  // 2) Alagamento e enxurrada
  let nAlag = nChuva;
  const elevacoes = [];
  if (soloSaturado && nAlag < 3) { nAlag += 1; elevacoes.push('solo saturado eleva um nível'); }
  if (cem72 && cem72.acc_72h >= 30 && nAlag < 3) { nAlag += 1; elevacoes.push('CEMADEN ≥ 30 mm/72 h eleva um nível'); }
  nAlag = Math.min(3, Math.max(nAlag, maxSev(avChuva)));
  const frasesAlag = ['Risco baixo de alagamento/enxurrada nas próximas 48 h.',
    'Atenção a pontos baixos e bocas de lobo: chuva prevista sobre solo já úmido pode gerar enxurrada localizada.',
    'Risco alto de alagamento e enxurrada, sobretudo em áreas de suscetibilidade alta mapeadas (IPT/CPRM) e margens de córregos: monitorar e preparar resposta.',
    'Risco muito alto: chuva forte sobre solo saturado; prontidão, monitoramento contínuo e aviso preventivo a áreas de risco. Não é certeza de alagamento, é condição favorável.'];
  const numAlag = `${chuva48 === null ? 'Sem mm previstos na reserva' : `Previstos ${nf(chuva48)} mm em 48 h`} + ` +
    `<strong>${nf(solo30, 0)} mm medidos em 30 dias</strong> (15 dias: ${nf(solo15, 0)} mm; 7 dias: ${nf(solo7, 0)} mm; mês a ${nf(a.mes.pct_normal, 0)}% da normal)` +
    `${soloSaturado ? ' = solo saturado' : ''}. CEMADEN, maior estação: ` +
    (cem96 ? `${esc(cem96.nome_estacao)} com ${nf(cem96.acc_96h)} mm/96 h` : 'sem leitura') +
    (cem72 ? `; maior em 72 h: ${esc(cem72.nome_estacao)}, ${nf(cem72.acc_72h)} mm` : '') +
    (cem24 ? `; maior em 24 h: ${esc(cem24.nome_estacao)}, ${nf(cem24.acc_24h)} mm` : '') + '.' +
    (elevacoes.length ? ` Elevações aplicadas: ${elevacoes.join('; ')}.` : '');
  const fonteAlag = `Fontes: ${reserva ? 'CPTEC/INPE (reserva)' : 'Open-Meteo (modelo)'}; ANA 58204000 (chuva medida); CEMADEN (3 pluviômetros). ` +
    `Contexto: há áreas de suscetibilidade alta a inundação/enxurrada mapeadas pela carta IPT/CPRM 2015 — ver <a href="mapas.html">Mapas temáticos</a>. Sem mancha por tempo de retorno, não se afirma onde alaga.`;

  // 3) Rio Paraíba e Mottas
  const pctRio = Math.max(par.nivel_percentil_geral ?? 0, par.vazao_percentil_geral ?? 0);
  const nParaiba = nivelPorLimiares(pctRio, [75, 90, 97]) ?? 0;
  const distMot = mot.distancia_extravasamento_m;
  const nMot = distMot === null || distMot === undefined ? 0 : distMot < 0.5 ? 3 : distMot < 1.5 ? 2 : distMot < 3 ? 1 : 0;
  const nRio = Math.max(nParaiba, nMot);
  const frasesRio = ['Rios em condição normal; monitoramento de rotina.',
    'Rio acima do habitual: acompanhar a evolução diária, sem providência imediata.',
    'Rio alto em relação à série: atenção a margens, acessos ribeirinhos e obras no leito/margem.',
    'Rio muito alto em relação à série: atenção máxima a áreas ribeirinhas e monitoramento contínuo.'];
  const numRio = `Paraíba em ${dataBR(par.atual.data)}: nível médio ${nf(par.atual.nivel_medio / 100, 2)} m, vazão ${nf(par.atual.vazao_media, 0)} m³/s, ` +
    `<strong>percentil ${nf(pctRio, 0)}</strong> da série desde 2018. Mottas: cota ${nf(mot.atual.valor_convertido, 2)} m, ` +
    `<strong>a ${nf(distMot, 2)} m do extravasamento</strong> (582,14 m); percentil ${nf(mot.percentil_atual, 0)} da série curta desde mai/2025, por isso a distância ao extravasamento pesa mais que o percentil.`;
  const fonteRio = `Fontes: ANA 58204000 (Paraíba); SP Águas/SIBH 2D-067 (Mottas). Percentil compara com a própria série da estação, não é cota de inundação.`;

  // 4) Calor
  let nCalor = nivelPorLimiares(tmax48, [32, 35, 38]) ?? 0;
  nCalor = Math.max(nCalor, maxSev(avCalor));
  const frasesCalor = ['Sem calor extremo previsto; rotina normal de hidratação.',
    'Calor forte: hidratação e sombra para equipes de campo, atenção a idosos e crianças.',
    'Calor muito forte: reorganizar trabalho externo para manhã/fim de tarde, hidratação reforçada e pausas.',
    'Calor extremo: suspender ou reduzir esforço físico externo no pico, atenção redobrada a grupos vulneráveis.'];
  const numCalor = `Máxima prevista de <strong>${nf(tmax48, 0)} °C</strong> em 48 h` +
    (tmax72 !== null ? ` e ${nf(tmax72, 0)} °C em 72 h` : '') +
    (dias[0] ? ` (hoje ${nf(dias[0].tmax, 0)} °C, amanhã ${nf(dias[1]?.tmax, 0)} °C)` : '') + '.';
  const fonteCalor = `Fonte: ${reserva ? 'CPTEC/INPE (reserva)' : 'Open-Meteo (modelo)'}` +
    (avCalor.length ? `; aviso INMET vigente eleva o nível: ${avCalor.map(fmtAviso).join('; ')}.` : '; sem aviso INMET de onda de calor vigente no snapshot.');

  return `<div class="card-obs mt-3"><div class="rotulo"><i class="bi bi-signpost-split"></i> Leitura cruzada — o que isso significa</div>
    <p class="leitura">Cruzamento já feito para você: previsão × avisos do INMET × chuva medida (ANA/CEMADEN) × rios.
    Cor é nível de atenção pelas regras abaixo, não certeza de evento. ${horaDados}</p>
    <div class="row row-cols-1 row-cols-md-2 row-cols-xl-4 g-3">
      ${cardSemaforo('bi-cloud-rain-heavy', 'Chuva forte — próximas 48 h', nChuva, frasesChuva[nChuva], numChuva, fonteChuva)}
      ${cardSemaforo('bi-water', 'Alagamento e enxurrada', nAlag, frasesAlag[nAlag], numAlag, fonteAlag)}
      ${cardSemaforo('bi-tsunami', 'Rio Paraíba e Mottas', nRio, frasesRio[nRio], numRio, fonteRio)}
      ${cardSemaforo('bi-thermometer-sun', 'Calor', nCalor, frasesCalor[nCalor], numCalor, fonteCalor)}
    </div>
    <details class="mt-3"><summary class="fw-semibold">Como calculamos (limiares)</summary>
      <ul class="leitura mb-0">
        <li><strong>Chuva 48 h</strong> (hoje + amanhã previstos): &lt; 10 mm verde; 10–&lt;30 amarelo; 30–&lt;60 laranja; ≥ 60 vermelho. Um único dia ≥ 50 mm eleva no mínimo a laranja.</li>
        <li><strong>Alagamento/enxurrada</strong>: parte do nível da chuva e eleva um nível se o solo estiver saturado (ANA &gt; 300 mm em 30 dias ou &gt; 150 mm em 15 dias) e mais um se algum pluviômetro CEMADEN tiver ≥ 30 mm em 72 h, até o vermelho. Suscetibilidade IPT/CPRM entra como contexto de onde olhar, não como previsão de mancha.</li>
        <li><strong>Rio Paraíba</strong>: percentil do nível/vazão na série desde 2018 — &lt; 75 verde; 75–&lt;90 amarelo; 90–&lt;97 laranja; ≥ 97 vermelho. <strong>Mottas</strong>: distância ao extravasamento — &gt; 3 m verde; 1,5–3 m amarelo; 0,5–&lt;1,5 m laranja; &lt; 0,5 m vermelho. Vale o maior dos dois.</li>
        <li><strong>Calor</strong>: maior máxima prevista em 48 h — &lt; 32 °C verde; 32–&lt;35 amarelo; 35–&lt;38 laranja; ≥ 38 vermelho.</li>
        <li><strong>Aviso INMET vigente</strong> eleva o semáforo do tema no mínimo à severidade do aviso (Perigo Potencial = amarelo; Perigo = laranja; Grande Perigo = vermelho).</li>
        <li>Sem Open-Meteo, usa-se a reserva CPTEC/INPE + INMET, sem mm previstos: a chuva parte da condição descrita e a confiança indicada cai para baixa.</li>
      </ul></details></div>`;
}

async function carregarPrevisaoTopo(clima, ctx) {
  const el = document.getElementById('previsao-topo'); if (!el) return;
  try {
    const url = 'https://api.open-meteo.com/v1/forecast?latitude=-22.8167&longitude=-45.1928'
      + '&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,relative_humidity_2m_mean,sunrise,sunset'
      + '&hourly=weather_code,temperature_2m,precipitation,precipitation_probability,wind_speed_10m,relative_humidity_2m'
      + '&timezone=America%2FSao_Paulo&forecast_days=7';
    const r = await fetch(url);
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const j = await r.json(), d = j.daily;
    const h = j.hourly || {time: []};
    const dias = d.time.map((data, i) => { const [icone, descricao] = WMO[d.weather_code[i]] || ['bi-cloud', 'Condição ' + d.weather_code[i]];
      const horas = h.time.map((t, k) => ({t, k})).filter(x => x.t.slice(0, 10) === data).map(({t, k}) => {
        const [ic, desc] = WMO[h.weather_code[k]] || ['bi-cloud', ''];
        return {hora: t.slice(11, 16), icone: ic, descricao: desc, temp: h.temperature_2m[k],
          chuva: h.precipitation[k], prob: h.precipitation_probability ? h.precipitation_probability[k] : null,
          vento: h.wind_speed_10m[k], umidade: h.relative_humidity_2m ? h.relative_humidity_2m[k] : null}; });
      return {data, icone, descricao, tmin: d.temperature_2m_min[i], tmax: d.temperature_2m_max[i],
        chuva: d.precipitation_sum[i], prob: d.precipitation_probability_max[i],
        vento: d.wind_speed_10m_max[i], umidade: d.relative_humidity_2m_mean ? d.relative_humidity_2m_mean[i] : null,
        nascer: d.sunrise ? d.sunrise[i].slice(11, 16) : null, por: d.sunset ? d.sunset[i].slice(11, 16) : null, horas}; });
    const agora = new Date().toLocaleString('pt-BR', {timeZone: 'America/Sao_Paulo'});
    const nvDias = ctx ? dias.map(d => niveisDoDia(d, ctx)) : null;
    el.innerHTML = cardPrevisao(dias, `Fonte: Open-Meteo (modelo, sem chave), consultado no seu navegador em ${agora}. Chuva em mm previstos no dia e, entre parênteses, a maior probabilidade horária do dia; vento é a rajada máxima diária prevista; umidade é a média diária prevista.`, nvDias);
    ligarCardsPrevisao(dias, nvDias);
    const lc = document.getElementById('leitura-cruzada'); if (lc && ctx) lc.innerHTML = blocoLeituraCruzada(dias, false, ctx);
  } catch (e) {
    // Reserva: previsão guardada no snapshot (CPTEC/INPE + INMET).
    const COND = COND_CPTEC;
    const dias = (clima.previsao_cptec || []).slice(0, 7).map(p => {
      const i = (clima.previsao_inmet || []).find(x => x.data_prevista === p.data_previsao && x.periodo === 'tarde');
      const [icone, descricao] = COND[p.condicao] || ['bi-cloud', i ? i.resumo : p.condicao];
      return {data: p.data_previsao, icone, descricao: i ? i.resumo : descricao, tmin: p.minima, tmax: p.maxima,
        chuva: null, prob: null, vento: null, umidade: null}; });
    const nvDiasR = ctx ? dias.map(d => niveisDoDia(d, ctx)) : null;
    el.innerHTML = dias.length
      ? cardPrevisao(dias, `Open-Meteo indisponível no momento; exibindo a previsão guardada no snapshot: CPTEC/INPE (condição e temperaturas) e INMET (resumo da tarde), coletada em ${dataBR((clima.previsao_cptec[0] || {}).data_coleta)}. Sem chuva prevista em mm, probabilidade, vento e umidade nesta reserva.`, nvDiasR)
      : '<div class="alert alert-warning">Previsão do tempo indisponível no momento (Open-Meteo não respondeu e não há previsão guardada no snapshot).</div>';
    if (dias.length) ligarCardsPrevisao(dias, nvDiasR);
    const lc2 = document.getElementById('leitura-cruzada'); if (lc2 && ctx) lc2.innerHTML = blocoLeituraCruzada(dias, true, ctx);
  }
}

/* ================= PERGUNTE AOS DADOS (IA pública via Cloudflare Worker) ================= */
// Endereço do intermediário (Cloudflare Worker) que guarda a chave do Gemini.
// Depois de publicar o Worker, troque o placeholder pela URL real dele.
const IA_ENDPOINT = 'https://observatorio-ia.cristofersonfontes.workers.dev';
function limparLatex(txt) {
  return String(txt ?? '')
    .replace(/\$\$([\s\S]*?)\$\$/g, '$1').replace(/\$([^$\n]*)\$/g, '$1')
    .replace(/\\text\{([^}]*)\}/g, '$1').replace(/\\mathrm\{([^}]*)\}/g, '$1')
    .replace(/\\,/g, ' ').replace(/\\times/g, '×').replace(/\\approx/g, '≈')
    .replace(/\\leq/g, '≤').replace(/\\geq/g, '≥').replace(/\\%/g, '%')
    .replace(/\\[a-zA-Z]+/g, '').replace(/[{}]/g, '');
}
function mdSimples(txt) {
  const linhas = esc(limparLatex(txt)).split('\n'); let html = '', emLista = false, emTabela = false;
  const inline = s => s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/`([^`]+)`/g, '<code>$1</code>');
  for (const l of linhas) {
    const t = l.trim();
    if (/^\|.*\|$/.test(t)) {
      if (/^\|[\s:|-]+\|$/.test(t)) continue;
      const cels = t.slice(1, -1).split('|').map(c => inline(c.trim()));
      if (emLista) { html += '</ul>'; emLista = false; }
      if (!emTabela) { html += '<div class="table-responsive"><table class="table table-sm tabela"><tbody>'; emTabela = true; }
      html += '<tr>' + cels.map(c => `<td>${c}</td>`).join('') + '</tr>'; continue;
    }
    if (emTabela) { html += '</tbody></table></div>'; emTabela = false; }
    if (/^[-*] /.test(t)) { if (!emLista) { html += '<ul>'; emLista = true; } html += `<li>${inline(t.slice(2))}</li>`; continue; }
    if (emLista) { html += '</ul>'; emLista = false; }
    if (/^#{1,3} /.test(t)) html += `<h3 class="h6 mt-2">${inline(t.replace(/^#{1,3} /, ''))}</h3>`;
    else if (t) html += `<p>${inline(t)}</p>`;
  }
  if (emLista) html += '</ul>';
  if (emTabela) html += '</tbody></table></div>';
  return html;
}
async function paginaIA() {
  const historico = [];
  const configurado = !IA_ENDPOINT.includes('SEU-SUBDOMINIO');
  $('#conteudo').innerHTML = `
    <h1>Pergunte aos dados</h1>
    <p class="subtitulo">Pergunte em linguagem comum sobre chuva, rios, alertas, território e os demais dados desta ferramenta.
    A resposta é gerada por IA (Google Gemini) a partir dos dados do Observatório, com fonte e período citados;
    confira números importantes nas telas da ferramenta. Limite de 20 perguntas por pessoa por dia.
    Não envie dados pessoais na pergunta.</p>
    ${configurado ? '' : '<div class="alert alert-warning">O assistente ainda está sendo configurado e volta em breve. As demais telas funcionam normalmente.</div>'}
    <div id="ia-conversa" class="mb-3"></div>
    <div class="card-obs">
      <label class="form-label fw-semibold" for="ia-pergunta">Sua pergunta sobre os dados de Guaratinguetá</label>
      <textarea id="ia-pergunta" class="form-control" rows="3" maxlength="2000"
        placeholder="Ex.: Quanto choveu em 2026 até agora comparado com a normal? Qual foi o maior dia de chuva da série? Como está a cota da Barragem dos Mottas?"></textarea>
      <div class="d-flex gap-2 mt-2">
        <button id="ia-enviar" class="btn btn-primary" ${configurado ? '' : 'disabled'}><i class="bi bi-send"></i> Perguntar</button>
        <button id="ia-limpar" class="btn btn-outline-secondary">Limpar conversa</button>
        <span id="ia-status" class="align-self-center text-muted small"></span>
      </div>
    </div>`;
  function bolha(quem, html) {
    const div = document.createElement('div');
    div.className = 'card-obs mb-2';
    div.innerHTML = `<div class="rotulo">${quem}</div><div>${html}</div>`;
    $('#ia-conversa').appendChild(div); div.scrollIntoView({behavior: 'smooth', block: 'end'});
    return div;
  }
  $('#ia-limpar').addEventListener('click', () => { historico.length = 0; $('#ia-conversa').innerHTML = ''; });
  async function perguntar() {
    const pergunta = $('#ia-pergunta').value.trim();
    if (!pergunta || !configurado) return;
    $('#ia-pergunta').value = '';
    bolha('Você', `<p>${esc(pergunta)}</p>`);
    const espera = bolha('Assistente', '<p class="text-muted mb-0">Consultando os dados…</p>');
    $('#ia-enviar').disabled = true; $('#ia-status').textContent = '';
    try {
      const r = await fetch(IA_ENDPOINT, {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({pergunta, historico})});
      const j = await r.json().catch(() => ({}));
      if (!r.ok || j.erro) throw new Error(j.erro || ('HTTP ' + r.status));
      historico.push({role: 'user', content: pergunta}, {role: 'assistant', content: j.resposta});
      const corpo = espera.querySelector('div:last-child');
      corpo.innerHTML = mdSimples(j.resposta);
      const acoes = document.createElement('div');
      acoes.className = 'd-flex gap-2 mt-2 nao-imprimir';
      acoes.innerHTML = `<button type="button" class="btn btn-outline-secondary btn-sm ia-pdf">
          <i class="bi bi-filetype-pdf"></i> Exportar em PDF</button>
        <button type="button" class="btn btn-outline-secondary btn-sm ia-copiar">
          <i class="bi bi-clipboard"></i> Copiar texto</button>`;
      corpo.appendChild(acoes);
      const respostaLimpa = limparLatex(j.resposta);
      acoes.querySelector('.ia-copiar').addEventListener('click', async ev => {
        const btn = ev.currentTarget;
        try { await navigator.clipboard.writeText(respostaLimpa);
          btn.innerHTML = '<i class="bi bi-check-lg"></i> Copiado';
        } catch (e) { btn.innerHTML = '<i class="bi bi-x-lg"></i> Não foi possível copiar'; }
        setTimeout(() => btn.innerHTML = '<i class="bi bi-clipboard"></i> Copiar texto', 2000);
      });
      acoes.querySelector('.ia-pdf').addEventListener('click', () => {
        const quando = new Date().toLocaleString('pt-BR');
        const janela = window.open('', '_blank');
        if (!janela) { $('#ia-status').textContent = 'O navegador bloqueou a janela de impressão; permita pop-ups para exportar.'; return; }
        janela.document.write(`<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
          <title>Resposta — Pergunte aos dados</title>
          <style>body{font-family:Georgia,serif;max-width:760px;margin:2rem auto;padding:0 1rem;color:#1c2b33;line-height:1.55}
          h1{font-size:1.3rem;border-bottom:3px solid #0d3b4c;padding-bottom:.4rem}
          .pergunta{background:#eef4f7;border-left:5px solid #14607a;padding:.7rem 1rem;margin:1rem 0}
          table{border-collapse:collapse;width:100%}td{border-bottom:1px solid #ccd6dc;padding:.3rem .5rem;text-align:left}
          footer{margin-top:2rem;border-top:1px solid #ccd6dc;padding-top:.6rem;font-size:.82rem;color:#5b6f7a}</style></head><body>
          <h1>Observatório de Guaratinguetá — Pergunte aos dados</h1>
          <p><strong>Data e hora:</strong> ${esc(quando)}</p>
          <div class="pergunta"><strong>Pergunta:</strong> ${esc(pergunta)}</div>
          ${mdSimples(j.resposta)}
          <footer>Resposta gerada por IA (Google Gemini) a partir dos dados do Observatório de Informações Geográficas e
          Meteorológicas de Guaratinguetá, com fonte e período citados no texto. Confira números importantes nas telas da
          ferramenta. Não substitui alertas oficiais da Defesa Civil/CEMADEN.</footer>
          </body></html>`);
        janela.document.close(); janela.focus(); janela.print();
      });
    } catch (e) {
      espera.querySelector('div:last-child').innerHTML =
        `<p class="text-danger mb-0">${esc(e.message)}</p>`;
    } finally { $('#ia-enviar').disabled = false; }
  }
  $('#ia-enviar').addEventListener('click', perguntar);
  $('#ia-pergunta').addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) perguntar(); });
}

/* ================= ROTEADOR ================= */
const PAGINAS = {hoje: paginaHoje, dashboard: paginaDashboard, mapas: paginaMapas, chuva: paginaChuva,
  rios: paginaRios, alertas: paginaAlertas, territorio: paginaTerritorio, simulacao: paginaSimulacao,
  cronograma: paginaCronograma, relatorios: paginaRelatorios, metodologia: paginaMetodologia, ia: paginaIA};
document.addEventListener('DOMContentLoaded', async () => {
  const pagina = document.body.dataset.pagina;
  document.querySelectorAll('.nav-link').forEach(l => {
    if (l.dataset.pagina === pagina) l.classList.add('active');
  });
  try {
    await PAGINAS[pagina]();
  } catch (e) {
    $('#conteudo').innerHTML = `<div class="alert alert-danger">Falha ao carregar os dados desta tela: ${esc(e.message)}.
      Recarregue a página; se persistir, os dados desta tela estão indisponíveis no momento.</div>`;
  }
});
