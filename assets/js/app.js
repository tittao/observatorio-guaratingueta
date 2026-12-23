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

/* ================= HOJE ================= */
async function paginaHoje() {
  const [chuva, rios, reserv, alertas, clima, cem] = await Promise.all(
    ['chuva', 'rios', 'reservatorios', 'alertas', 'clima', 'cemaden'].map(dados));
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
  $('#conteudo').innerHTML = `
    <h1>Chuva — série histórica</h1>
    <p class="subtitulo">Estação ANA 58204000, diária desde dez/2018. Dia sem leitura não é zero: entra como falha e sai das comparações.
    Normal climatológica é do Climate-Data.org 1991–2021 (modelo), usada só como referência de percentual.</p>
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
    <h2>Contexto ENSO</h2>
    <div class="row g-3"><div class="col-lg-8">${cardGrafico('g-oni', 'Oceanic Niño Index — últimas 24 temporadas',
      `Atual: ${nf(clima.oni_atual.oni, 2)} (${esc(clima.oni_atual.fase)}, ${esc(clima.oni_atual.temporada)}/${clima.oni_atual.ano}). El Niño ≥ +0,5; La Niña ≤ −0,5. É contexto de fundo; a chuva local responde também a frentes e convecção de verão.`,
      clima.meta, null, 'grafico-medio')}</div></div>`;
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
  const [alertas, chuva] = await Promise.all(['alertas', 'chuva'].map(dados));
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
  const terr = await dados('territorio');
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
    </div>`;
  const principais = ['15', '3', '24', '9', '21'];
  grafico('g-mb', 'line', terr.mapbiomas['15'].serie.map(x => x[0]),
    principais.map((id, i) => linha(nomeClasse[id], terr.mapbiomas[id].serie.map(x => x[1]),
      [CORES.ambar, CORES.verde, CORES.vermelho, CORES.roxo, CORES.cinza][i])), {unidade: 'ha', maxTicks: 9});
  grafico('g-pop', 'bar', terr.contexto_municipal.map(r => r.ano),
    [barra('População estimada', terr.contexto_municipal.map(r => r.populacao_estimada_ibge), CORES.azulClaro)], {unidade: 'habitantes', maxTicks: 13});
}

/* ================= CRONOGRAMA OPERACIONAL ================= */
async function paginaCronograma() {
  const [chuva, clima] = await Promise.all(['chuva', 'clima'].map(dados));
  const aptidao = m => {
    const n = chuva.normais[m - 1], clim = chuva.climatologia_mensal[m - 1];
    const chuvaMes = clim.serie.mediana ?? n.precipitacao_mm;
    const nivel = chuvaMes < 60 ? ['Favorável', 'est-normal'] : chuvaMes < 130 ? ['Atenção', 'est-atencao'] : ['Crítico', 'est-critico'];
    return {n, clim, nivel};
  };
  $('#conteudo').innerHTML = `
    <h1>Cronograma operacional</h1>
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
    <h2>Leitura operacional</h2>
    <div class="card-obs">
      <p><strong>Maio a agosto</strong> é a janela estrutural: menor chuva, menor umidade, solo mais seco. Pavimentação, terraplanagem e obras de drenagem de maior porte devem ser programadas para fechar antes de setembro.</p>
      <p><strong>Setembro a novembro</strong> é a transição que mais engana: a chuva volta antes do verão e, na série recente, setembro e novembro já foram meses recordes. É o período de limpar boca de lobo, desassorear trecho crítico e revisar motobomba, não de abrir frente nova de terraplanagem.</p>
      <p><strong>Dezembro a março</strong> concentra a chuva e os dias ≥ 25 mm. Serviço sensível só com janela curta confirmada na previsão e plano de contingência; a prioridade vira resposta a alagamento, queda de árvore e erosão.</p>
      ${fonte(chuva.meta)}</div>`;
  grafico('g-cron', 'bar', MESES, [barra('Normal modelada', chuva.normais.map(n => n.precipitacao_mm), CORES.cinza),
    barra('Mediana série ANA', chuva.climatologia_mensal.map(m => m.serie.mediana), CORES.azul)], {unidade: 'mm'});
  grafico('g-era5clim', 'line', MESES, [linha('Temp. máxima média °C', clima.era5_climatologia_mensal.map(m => m.temp_max_media), CORES.vermelho),
    linha('Temp. mínima média °C', clima.era5_climatologia_mensal.map(m => m.temp_min_media), CORES.azulClaro)], {unidade: '°C'});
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
  const cem = await dados('cemaden');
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
     legenda: [['Baixa', '#fee08b'], ['Média', '#fdae61'], ['Alta', '#d73027']]}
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
      if (def.id === 'rios') {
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
    <h1>Simulação de exposição — triagem</h1>
    <div class="alert alert-warning"><strong>Isto é triagem, não previsão.</strong> Destaca setores censitários pelo afastamento do centroide
    ao curso d’água mais próximo (hidrografia FBDS), sem modelo hidráulico, sem batimetria e sem rede de drenagem urbana.
    Serve para dimensionar população potencialmente exposta e priorizar vistoria. Alerta oficial é da Defesa Civil e do CEMADEN.</div>
    <div class="row g-3">
      <div class="col-lg-3"><div class="card-obs">
        <div class="rotulo">Cenário — faixa de proximidade ao rio: <span id="faixa-valor">250 m</span></div>
        <input type="range" class="form-range" id="faixa" min="50" max="1000" step="50" value="250">
        <div class="d-grid gap-2 mt-2">
          <button class="btn btn-outline-primary btn-sm cenario" data-faixa="150">Chuva forte local (150 m)</button>
          <button class="btn btn-outline-primary btn-sm cenario" data-faixa="250">Cheia do Paraíba (250 m)</button>
          <button class="btn btn-outline-primary btn-sm cenario" data-faixa="500">Liberação grande de montante (500 m)</button>
        </div>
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
      <div class="rotulo">População nos setores destacados</div>
      <div class="valor">${ni(pop)}</div>
      <div class="leitura">${n} setores com centroide a até ${faixa} m de um curso d’água
      (${nf(100 * pop / totalPop)}% da população do Censo 2022), ${ni(dom)} domicílios.
      Setor grande de área rural entra inteiro mesmo com a ocupação longe do rio: o número é teto de exposição, não estimativa de atingidos.</div>`;
  }
  desenhar(250);
  $('#faixa').addEventListener('input', ev => { $('#faixa-valor').textContent = ev.target.value + ' m'; desenhar(+ev.target.value); });
  document.querySelectorAll('.cenario').forEach(b => b.addEventListener('click', () => {
    $('#faixa').value = b.dataset.faixa; $('#faixa-valor').textContent = b.dataset.faixa + ' m'; desenhar(+b.dataset.faixa);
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
  const secaoRel = (icone, titulo, conteudo) =>
    `<h3 class="rel-secao"><i class="bi ${icone}"></i> ${esc(titulo)}</h3>${conteudo}`;
  const blocoRel = (icone, titulo, texto, cls = 'rel-bloco') =>
    `<div class="${cls}"><div class="fw-semibold"><i class="bi ${icone}"></i> ${esc(titulo)}</div><div>${texto}</div></div>`;
  const sevBadge = sev => { const cor = {'Perigo Potencial': '#b8860b', 'Perigo': '#d35400', 'Grande Perigo': '#b3261e'}[sev] || '#5b6f7a';
    const ic = sev === 'Grande Perigo' ? 'bi-exclamation-octagon-fill' : sev === 'Perigo' ? 'bi-exclamation-triangle-fill' : 'bi-exclamation-circle-fill';
    return `<span class="badge-estagio" style="background:${cor}"><i class="bi ${ic}"></i> ${esc(sev)}</span>`; };
  const iconeAlerta = desc => /calor/i.test(desc) ? 'bi-thermometer-sun' : /tempestade/i.test(desc) ? 'bi-cloud-lightning-rain'
    : /chuva|acumulado/i.test(desc) ? 'bi-cloud-rain-heavy' : /vento|vendaval/i.test(desc) ? 'bi-wind' : 'bi-exclamation-triangle';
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
      ${secaoRel('bi-clipboard-data', 'Situação', tabela(['Indicador', 'Valor'],
        [[`<i class="bi bi-cloud-rain"></i> Chuva do mês (${MESES_L[a.mes.mes - 1]})`, `${nf(a.mes.total_mm)} mm (${nf(a.mes.pct_normal, 0)}% da normal)`],
         [`<i class="bi bi-calendar3"></i> Chuva acumulada no ano`, `${nf(a.ano.total_mm)} mm (${nf(a.pct_normal_anual, 0)}% da normal anual modelada); ${a.ano.dias_25mm} dias ≥ 25 mm`],
         [`<i class="bi bi-tsunami"></i> Rio Paraíba do Sul`, `${nf(par.atual.vazao_media, 0)} m³/s (percentil ${nf(par.vazao_percentil_geral, 0)} da série 2018–2026)`],
         [`<i class="bi bi-water"></i> Barragem dos Mottas`, `${nf(mot.atual.valor_convertido, 2)} m, a ${nf(mot.distancia_extravasamento_m, 2)} m do extravasamento`]]))}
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
      ${blocoRel('bi-info-circle', 'Como ler', 'Extremos medidos na estação ANA e desastres registrados no Atlas são séries diferentes: a primeira é medição contínua desde dez/2018; a segunda depende de informe municipal e cobre 2006–2024.')}
      ${secaoRel('bi-cloud-rain-heavy', 'Maiores chuvas diárias medidas', tabela(['Data', 'Chuva diária (mm)'], chuva.extremos_diarios.slice(0, 15).map(r => [dataBR(r.data), nf(r.mm)])))}
      ${secaoRel('bi-calendar-range', 'Janelas móveis recordes', tabela(['Janela móvel recorde', 'Total (mm)', 'Período'],
        Object.entries(chuva.janelas_recordes).map(([k, v]) => [k, nf(v.total_mm), `${dataBR(v.inicio)} a ${dataBR(v.fim)}`])))}
      ${secaoRel('bi-exclamation-octagon', 'Desastres registrados no Atlas', tabela(['Data do desastre', 'Tipo', 'Óbitos', 'Desabrigados', 'Desalojados'],
        alertas.atlas.map(r => [dataBR(r.data_iso), esc(r.tipo_desastre), ni(r.obitos), ni(r.desabrigados), ni(r.desalojados)])))}
      ${blocoRel('bi-check2-square', 'Conclusão', 'O risco municipal combina dia extremo isolado (pressão em microdrenagem e enxurrada) com janela longa encharcada (movimento de massa e cheia de várzea). Os dois mecanismos pedem gatilhos diferentes: intensidade de 24 h para o primeiro, acumulado de 30–90 dias para o segundo.')}${refs()}${carimbo()}`,
    ficha: () => { const urbana = terr.mapbiomas['24'].serie, floresta = terr.mapbiomas['3'].serie;
      const pop = terr.contexto_municipal.filter(r => r.populacao_estimada_ibge).at(-1); return `
      <h2>Ficha territorial do município</h2>
      ${secaoRel('bi-geo-alt', 'Indicadores', tabela(['Indicador', 'Valor', 'Referência'],
        [['População estimada', ni(pop.populacao_estimada_ibge) + ' hab.', `IBGE ${pop.ano}`],
         ['Área urbana', `${ni(urbana.at(-1)[1])} ha`, `MapBiomas ${urbana.at(-1)[0]}; era ${ni(urbana[0][1])} ha em ${urbana[0][0]}`],
         ['Floresta', `${ni(floresta.at(-1)[1])} ha`, `MapBiomas ${floresta.at(-1)[0]}`],
         ['APP total', `${ni(terr.fbds.app_total_ha)} ha`, 'FBDS'],
         ['APP antropizada', `${ni(terr.fbds.app_antropizada_ha)} ha (${nf(100 * terr.fbds.app_antropizada_ha / terr.fbds.app_total_ha, 0)}%)`, 'FBDS'],
         ['Rede de drenagem mapeada', `${nf(terr.fbds.rios_simples_km, 0)} km`, 'FBDS'],
         ['Nascentes mapeadas', ni(terr.fbds.nascentes), 'FBDS'],
         ['Alta/muito alta vulnerabilidade', `${ni(terr.ipvs_2022.filter(g => g.grupo.includes('Alta')).reduce((s, g) => s + g.n_pessoas, 0))} pessoas`, 'IPVS/SEADE 2022'],
         ['Desastres registrados', `${alertas.atlas_totais.registros} (2006–2024)`, 'Atlas Sedec/MIDR']]))}
      ${blocoRel('bi-eye', 'Leitura', 'Urbanização dobrada em quarenta anos sobre APP em grande parte antropizada é o vetor estrutural do risco de alagamento; a recuperação florestal no restante do município não compensa a impermeabilização da várzea ocupada.')}${refs()}${carimbo()}`; },
    reservatorios: () => `
      <h2>Relatório de reservatórios e defluência</h2>
      ${secaoRel('bi-tsunami', 'Situação atual', tabela(['Reservatório', 'Posição', 'Volume útil', 'Afluente', 'Defluente', 'Vertida', 'Mediana do mesmo dia (anos ant.)'],
        ['PARAIBUNA', 'SANTA BRANCA', 'JAGUARI', 'FUNIL'].map(n => { const r = reserv.reservatorios[n], u = r.atual;
          return [esc(r.nome), r.montante_de_guaratingueta ? 'montante' : 'jusante', `${nf(u.volume_util_pct)}%`,
            `${nf(u.vazao_afluente, 0)} m³/s`, `${nf(u.vazao_defluente, 0)} m³/s`, `${nf(u.vazao_vertida, 0)} m³/s`,
            `${nf(r.volume_mesmo_dia_anos_anteriores.mediana)}%`]; })))}
      <div class="grafico-medio"><canvas id="g-rel-vol"></canvas></div>
      ${secaoRel('bi-graph-up', 'Correlação com a vazão em Guaratinguetá', tabela(['Defasagem (dias)', 'Correlação defluência × vazão em Guaratinguetá', 'n'],
        reserv.correlacao_defluencia_vazao_guaratingueta.map(c => [c.defasagem_dias, nf(c.r, 3), ni(c.n)])))}
      ${blocoRel('bi-check2-square', 'Conclusão', esc(reserv.leitura) + ' Para decisão local, o sinal útil é mudança de patamar de defluência/vertimento em Santa Branca e Jaguari, com chegada em 3–4 dias, somada à previsão de chuva na bacia incremental.')}${refs()}${carimbo()}`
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
      espera.querySelector('div:last-child').innerHTML = mdSimples(j.resposta);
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
