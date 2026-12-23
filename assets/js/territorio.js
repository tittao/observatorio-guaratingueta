/**
 * Território: MapBiomas, IPVS 2022 e população/PIB (snapshot data/clima.json).
 */
import { fmt, el, buscarJSON, preencherRodape } from './comum.js';

const ROTULOS = {
  '1.1. Forest Formation': 'Floresta', '2.1. Wetland': 'Área alagável',
  '2.3. Grassland Formation': 'Campo', '3.1. Pasture': 'Pastagem',
  '3.2. Agriculture': 'Agricultura', '3.3. Forest Plantation': 'Silvicultura',
  '3.4. Mosaic of Uses': 'Mosaico de usos', '4.2. Urban Area': 'Área urbana',
  '4.6. Other non Vegetated Areas': 'Outras áreas não vegetadas',
  '5.1. River, Lake and Ocean': 'Água',
};

function kpi(titulo, valor, detalhe) {
  const col = el('div', '', 'col-6 col-lg-3');
  const card = el('div', '', 'card h-100'); const body = el('div', '', 'card-body');
  body.append(el('div', titulo, 'card-titulo'), el('div', valor, 'valor-medio'),
    el('div', detalhe, 'text-secondary small'));
  card.append(body); col.append(card); return col;
}

async function carregar() {
  let d;
  try { d = await buscarJSON('data/clima.json'); } catch (e) {
    const erro = document.getElementById('erro');
    erro.textContent = `Não foi possível carregar data/clima.json (${e.message}).`;
    erro.classList.remove('d-none'); return;
  }
  const serie = classe => Object.fromEntries(d.mapbiomas_ha[classe] ?? []);
  const urbana = serie('4.2. Urban Area'); const floresta = serie('1.1. Forest Formation');
  const pop = d.contexto_municipal.filter(c => c.populacao_estimada_ibge);
  const alta = d.ipvs_2022.filter(g => g.grupo.startsWith('Alta') || g.grupo.startsWith('Muito Alta'))
    .reduce((s, g) => s + g.n_pessoas, 0);
  document.getElementById('kpis').replaceChildren(
    kpi('Área urbana 2025', `${fmt(urbana[2025], 0)} ha`,
      `${fmt(urbana[1985], 0)} ha em 1985 (mais que dobrou)`),
    kpi('Floresta 2025', `${fmt(floresta[2025], 0)} ha`,
      `${fmt(floresta[1985], 0)} ha em 1985`),
    kpi('Alta/muito alta vulnerabilidade', `${fmt(alta, 0)} pessoas`, 'IPVS 2022 (SEADE)'),
    kpi(`População ${pop[pop.length - 1].ano}`,
      fmt(pop[pop.length - 1].populacao_estimada_ibge, 0), 'estimativa IBGE'),
  );

  const classes = ['4.2. Urban Area', '1.1. Forest Formation', '3.1. Pasture',
    '3.3. Forest Plantation', '3.2. Agriculture'];
  const cores = ['#c53030', '#238b45', '#b7791f', '#2b6cb0', '#805ad5'];
  new Chart(document.getElementById('grafico-mapbiomas'), {
    type: 'line',
    data: { labels: (d.mapbiomas_ha[classes[0]] ?? []).map(([ano]) => ano),
      datasets: classes.map((classe, i) => ({
        label: ROTULOS[classe], pointRadius: 0, borderColor: cores[i],
        data: (d.mapbiomas_ha[classe] ?? []).map(([, ha]) => ha) })) },
    options: { responsive: true, scales: { y: { title: { display: true, text: 'hectares' } } } },
  });
  new Chart(document.getElementById('grafico-ipvs'), {
    type: 'bar',
    data: { labels: d.ipvs_2022.map(g => g.grupo.replace(' Vulnerabilidade', '')),
      datasets: [{ label: 'Pessoas', data: d.ipvs_2022.map(g => g.n_pessoas),
        backgroundColor: ['#2f855a', '#68d391', '#f6e05e', '#f6ad55', '#e53e3e', '#742a2a'] }] },
    options: { responsive: true, plugins: { legend: { display: false } } },
  });
  new Chart(document.getElementById('grafico-populacao'), {
    type: 'line',
    data: { labels: pop.map(c => c.ano),
      datasets: [{ label: 'População estimada', pointRadius: 0, borderColor: '#1d4e5f',
        data: pop.map(c => c.populacao_estimada_ibge) }] },
    options: { responsive: true },
  });
}

preencherRodape(); carregar();
