/**
 * Cronograma Meteorológico: panorama das normais climatológicas mensais.
 */
import { fmt, MESES, el, buscarJSON, preencherRodape, ligarImprimir } from './comum.js';

/**
 * Aptidão operacional simples a partir dos dias chuvosos do mês.
 * @param {number} diasChuvosos dias chuvosos na normal
 * @param {number} [umidade] umidade média (%); pintura exige < 80
 * @returns {{rotulo:string, classe:string}}
 */
function aptidao(diasChuvosos, umidade) {
  if (umidade !== undefined && umidade >= 80) return { rotulo: 'Crítico', classe: 'text-bg-danger' };
  if (diasChuvosos > 12) return { rotulo: 'Crítico', classe: 'text-bg-danger' };
  if (diasChuvosos > 6) return { rotulo: 'Atenção', classe: 'text-bg-warning' };
  return { rotulo: 'Favorável', classe: 'text-bg-success' };
}

/** Carrega as normais do snapshot e monta gráfico e tabela. */
async function carregar() {
  let normais;
  try {
    normais = (await buscarJSON('data/clima.json')).normais;
  } catch (e) {
    const erro = document.getElementById('erro');
    erro.textContent = `Não foi possível carregar data/clima.json (${e.message}).`;
    erro.classList.remove('d-none'); return;
  }
  new Chart(document.getElementById('grafico-normal'), {
    data: { labels: normais.map(n => MESES[n.mes - 1].slice(0, 3)),
      datasets: [
        { type: 'bar', label: 'Chuva normal (mm)', yAxisID: 'y1',
          data: normais.map(n => n.precipitacao_mm), backgroundColor: 'rgba(29,78,95,.55)' },
        { type: 'line', label: 'Temp. máxima média (°C)', yAxisID: 'y',
          data: normais.map(n => n.temp_max), borderColor: '#c05621', tension: .3 },
        { type: 'line', label: 'Temp. mínima média (°C)', yAxisID: 'y',
          data: normais.map(n => n.temp_min), borderColor: '#2b6cb0', tension: .3 },
      ] },
    options: { responsive: true, interaction: { mode: 'index' },
      scales: { y: { title: { display: true, text: '°C' } },
                y1: { position: 'right', grid: { drawOnChartArea: false },
                      title: { display: true, text: 'mm' } } } },
  });

  const tbody = document.querySelector('#tabela-meses tbody');
  tbody.replaceChildren(...normais.map(n => {
    const tr = el('tr');
    [MESES[n.mes - 1], fmt(n.precipitacao_mm, 0), fmt(n.dias_chuvosos, 0),
     `${fmt(n.temp_max)} / ${fmt(n.temp_min)}`, fmt(n.umidade_pct, 0), fmt(n.horas_sol_dia)]
      .forEach(v => tr.append(el('td', v)));
    for (const a of [aptidao(n.dias_chuvosos), aptidao(n.dias_chuvosos),
                     aptidao(n.dias_chuvosos, n.umidade_pct)]) {
      const td = el('td');
      td.append(el('span', a.rotulo, `badge ${a.classe}`));
      tr.append(td);
    }
    return tr;
  }));
}

preencherRodape(); ligarImprimir(); carregar();
