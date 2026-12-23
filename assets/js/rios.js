/**
 * Rios e Represas: Paraíba e Piagui (ANA), Mottas (SIBH), reservatórios ONS.
 */
import { fmt, fmtData, el, buscarJSON, preencherRodape } from './comum.js';

function kpi(titulo, valor, detalhe) {
  const col = el('div', '', 'col-6 col-lg-3');
  const card = el('div', '', 'card h-100'); const body = el('div', '', 'card-body');
  body.append(el('div', titulo, 'card-titulo'), el('div', valor, 'valor-medio'),
    el('div', detalhe, 'text-secondary small'));
  card.append(body); col.append(card); return col;
}

const ultimo = lista => lista[lista.length - 1];

async function carregar() {
  let d;
  try { d = await buscarJSON('data/rios.json'); } catch (e) {
    const erro = document.getElementById('erro');
    erro.textContent = `Não foi possível carregar data/rios.json (${e.message}).`;
    erro.classList.remove('d-none'); return;
  }
  const p = ultimo(d.paraiba_ana); const pi = ultimo(d.piagui_ana);
  const m = ultimo(d.mottas_sibh);
  const sb = ultimo(d.reservatorios['SANTA BRANCA']);
  document.getElementById('kpis').replaceChildren(
    kpi('Paraíba em Guaratinguetá', `${fmt(p.nivel_cm / 100, 2)} m`,
      `vazão ${fmt(p.vazao_m3s)} m³/s em ${fmtData(p.data)}`),
    kpi('Piagui (PCH Lavrinhas)', `${fmt(pi.vazao_m3s, 2)} m³/s`,
      `nível ${fmt(pi.nivel_cm / 100, 2)} m em ${fmtData(pi.data)}`),
    kpi('Barragem dos Mottas', `${fmt(m.cota_m, 2)} m`,
      `${fmt(d.mottas_cota_extravasamento_m - m.cota_m, 2)} m abaixo do extravasamento (${fmtData(m.data)})`),
    kpi('Santa Branca', `${fmt(sb.volume_util_pct)}% útil`,
      `defluência ${fmt(sb.defluente, 0)} m³/s em ${fmtData(sb.data)}`),
  );
  document.getElementById('nota-mottas').textContent =
    `Cota de extravasamento: ${fmt(d.mottas_cota_extravasamento_m, 2)} m. ` +
    'Telemetria SIBH desde maio/2025; a barragem fica em Aparecida e protege Guaratinguetá.';

  new Chart(document.getElementById('grafico-paraiba'), {
    data: { labels: d.paraiba_ana.map(x => x.data), datasets: [
      { type: 'line', label: 'Nível médio (cm)', yAxisID: 'y', pointRadius: 0,
        data: d.paraiba_ana.map(x => x.nivel_cm), borderColor: '#1d4e5f' },
      { type: 'line', label: 'Vazão média (m³/s)', yAxisID: 'y1', pointRadius: 0,
        data: d.paraiba_ana.map(x => x.vazao_m3s), borderColor: '#c05621' },
    ] },
    options: { responsive: true, scales: { x: { ticks: { maxTicksLimit: 8 } },
      y1: { position: 'right', grid: { drawOnChartArea: false } } } },
  });
  new Chart(document.getElementById('grafico-piagui'), {
    type: 'line',
    data: { labels: d.piagui_ana.map(x => x.data), datasets: [
      { label: 'Vazão (m³/s)', pointRadius: 0, borderColor: '#2b6cb0',
        data: d.piagui_ana.map(x => x.vazao_m3s) }] },
    options: { responsive: true, scales: { x: { ticks: { maxTicksLimit: 6 } } } },
  });
  new Chart(document.getElementById('grafico-mottas'), {
    type: 'line',
    data: { labels: d.mottas_sibh.map(x => x.data), datasets: [
      { label: 'Cota média (m)', pointRadius: 0, borderColor: '#238b45',
        data: d.mottas_sibh.map(x => x.cota_m) },
      { label: 'Extravasamento (m)', pointRadius: 0, borderDash: [6, 4],
        borderColor: '#c53030', data: d.mottas_sibh.map(() => d.mottas_cota_extravasamento_m) },
    ] },
    options: { responsive: true, scales: { x: { ticks: { maxTicksLimit: 6 } } } },
  });
  const cores = { PARAIBUNA: '#1d4e5f', 'SANTA BRANCA': '#2b6cb0', JAGUARI: '#238b45', FUNIL: '#a0aec0' };
  new Chart(document.getElementById('grafico-reservatorios'), {
    type: 'line',
    data: { labels: d.reservatorios.PARAIBUNA.map(x => x.data),
      datasets: Object.entries(d.reservatorios).map(([nome, serie]) => ({
        label: nome, pointRadius: 0, borderColor: cores[nome],
        data: serie.map(x => x.volume_util_pct) })) },
    options: { responsive: true, scales: { x: { ticks: { maxTicksLimit: 8 } },
      y: { title: { display: true, text: '% volume útil' } } } },
  });
}

preencherRodape(); carregar();
