/**
 * Alertas: INMET (vigentes e histórico), CEMADEN e SMS da Defesa Civil.
 */
import { fmt, el, buscarJSON, preencherRodape } from './comum.js';

function kpi(titulo, valor, detalhe) {
  const col = el('div', '', 'col-6 col-lg-3');
  const card = el('div', '', 'card h-100'); const body = el('div', '', 'card-body');
  body.append(el('div', titulo, 'card-titulo'), el('div', valor, 'valor-medio'),
    el('div', detalhe, 'text-secondary small'));
  card.append(body); col.append(card); return col;
}

async function carregar() {
  let d;
  try { d = await buscarJSON('data/alertas.json'); } catch (e) {
    const erro = document.getElementById('erro');
    erro.textContent = `Não foi possível carregar data/alertas.json (${e.message}).`;
    erro.classList.remove('d-none'); return;
  }
  document.getElementById('kpis').replaceChildren(
    kpi('Avisos INMET no banco', String(d.inmet_total), 'Guaratinguetá, 2026'),
    kpi('Vigentes agora', String(d.inmet_vigentes.length), 'snapshot da última coleta'),
    kpi('Alertas CEMADEN registrados', String(d.cemaden_total_registrado),
      'coleta horária ativa; nenhum para o município até o snapshot'),
    kpi('SMS Defesa Civil', String(d.defesa_civil_periodo.n),
      `${d.defesa_civil_periodo.inicio.slice(0, 10)} a ${d.defesa_civil_periodo.fim.slice(0, 10)}`),
  );

  const cores = { 'Perigo Potencial': 'warning', 'Perigo': 'danger', 'Grande Perigo': 'dark' };
  const vigentes = document.getElementById('vigentes');
  if (!d.inmet_vigentes.length) {
    vigentes.append(el('p', 'Nenhum aviso vigente no snapshot.', 'text-secondary'));
  }
  for (const a of d.inmet_vigentes) {
    const div = el('div', '', `alert alert-${cores[a.severidade] ?? 'info'}`);
    div.append(el('strong', `${a.descricao} — ${a.severidade}. `),
      document.createTextNode(`Vigência: ${a.inicio} a ${a.fim}.`));
    vigentes.append(div);
  }

  new Chart(document.getElementById('grafico-fenomeno'), {
    type: 'bar',
    data: { labels: d.inmet_por_fenomeno_severidade.map(x => `${x.descricao} (${x.severidade})`),
      datasets: [{ label: 'Avisos', data: d.inmet_por_fenomeno_severidade.map(x => x.n),
        backgroundColor: 'rgba(192,86,33,.65)' }] },
    options: { indexAxis: 'y', responsive: true, plugins: { legend: { display: false } } },
  });

  const meses = [...new Set([...d.inmet_por_mes.map(x => x.mes),
    ...d.defesa_civil_por_mes.map(x => x.mes)])].sort();
  const porMes = lista => Object.fromEntries(lista.map(x => [x.mes, x.n]));
  const inmet = porMes(d.inmet_por_mes); const sms = porMes(d.defesa_civil_por_mes);
  new Chart(document.getElementById('grafico-meses'), {
    type: 'bar',
    data: { labels: meses, datasets: [
      { label: 'INMET', data: meses.map(m => inmet[m] ?? 0),
        backgroundColor: 'rgba(29,78,95,.65)' },
      { label: 'SMS Defesa Civil', data: meses.map(m => sms[m] ?? 0),
        backgroundColor: 'rgba(35,139,69,.65)' },
    ] },
    options: { responsive: true },
  });

  document.querySelector('#tabela-sms tbody').replaceChildren(
    ...d.defesa_civil_por_tipo.map(t => {
      const tr = el('tr');
      tr.append(el('td', t.tipo), el('td', String(t.n)));
      return tr;
    }));
}

preencherRodape(); carregar();
