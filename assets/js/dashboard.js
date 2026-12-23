/**
 * Dashboard: chuva medida na estação ANA 58204000 (snapshot data/clima.json).
 */
import { fmt, fmtData, MESES, el, buscarJSON, preencherRodape, ligarImprimir } from './comum.js';

let dados = null;

/** Monta um card de KPI. */
function kpi(titulo, valor, detalhe) {
  const col = el('div', '', 'col-6 col-lg-3');
  const card = el('div', '', 'card h-100'); const body = el('div', '', 'card-body');
  body.append(el('div', titulo, 'card-titulo'), el('div', valor, 'valor-medio'),
    el('div', detalhe, 'text-secondary small'));
  card.append(body); col.append(card); return col;
}

/** Carrega o snapshot e preenche KPIs, gráfico e tabela. */
async function carregar() {
  try {
    dados = await buscarJSON('data/clima.json');
  } catch (e) {
    const erro = document.getElementById('erro');
    erro.textContent = `Não foi possível carregar data/clima.json (${e.message}).`;
    erro.classList.remove('d-none'); return;
  }
  const chuva = dados.chuva_ana;
  const normalAnual = dados.normais.reduce((s, n) => s + n.precipitacao_mm, 0);
  const anoAtual = chuva.anual[chuva.anual.length - 1];
  const pct = 100 * anoAtual.total_mm / normalAnual;
  document.getElementById('kpis').replaceChildren(
    kpi(`Acumulado em ${anoAtual.ano}`, `${fmt(anoAtual.total_mm)} mm`,
      `${fmt(pct, 0)}% da normal anual (${fmt(normalAnual, 0)} mm)`),
    kpi('Dias com chuva no ano', String(anoAtual.dias_chuva), 'acima de 0,2 mm/dia'),
    kpi('Maior dia da série', `${fmt(chuva.maior_dia_serie.mm)} mm`,
      fmtData(chuva.maior_dia_serie.data)),
    kpi('Série ANA 58204000', `${chuva.anual[0].ano}–${anoAtual.ano}`,
      'campo sem leitura nunca é zero'),
  );

  // Últimos 24 meses medidos × normal do mês.
  const ultimos = chuva.mensal.slice(-24);
  const normalPorMes = Object.fromEntries(dados.normais.map(n => [n.mes, n.precipitacao_mm]));
  new Chart(document.getElementById('grafico-mensal'), {
    data: { labels: ultimos.map(m => {
        const [ano, mes] = m.mes.split('-');
        return `${MESES[Number(mes) - 1].slice(0, 3)}/${ano.slice(2)}`;
      }),
      datasets: [
        { type: 'bar', label: 'Medido (mm)', data: ultimos.map(m => m.total_mm),
          backgroundColor: 'rgba(29,78,95,.65)' },
        { type: 'line', label: 'Normal (mm)',
          data: ultimos.map(m => normalPorMes[Number(m.mes.split('-')[1])]),
          borderColor: '#c05621', tension: .3, pointRadius: 0 },
      ] },
    options: { responsive: true, scales: { y: { title: { display: true, text: 'mm' } } } },
  });

  const tbody = document.querySelector('#tabela-anual tbody');
  tbody.replaceChildren(...[...chuva.anual].reverse().map(a => {
    const tr = el('tr');
    [String(a.ano), fmt(a.total_mm), `${a.dias_com_leitura}/${a.dias}`,
     String(a.dias_chuva), fmt(a.maior_dia_mm)]
      .forEach(v => tr.append(el('td', v)));
    return tr;
  }));
}

/** Exporta a série mensal em CSV (UTF-8 com BOM, separador ;). */
function exportarCSV() {
  if (!dados) return;
  const linhas = ['mes;total_mm;dias_com_leitura;dias;dias_com_chuva;maior_dia_mm'];
  for (const m of dados.chuva_ana.mensal) {
    linhas.push([m.mes, String(m.total_mm).replace('.', ','), m.dias_com_leitura,
      m.dias, m.dias_chuva, String(m.maior_dia_mm).replace('.', ',')].join(';'));
  }
  const blob = new Blob(['\ufeff' + linhas.join('\n')], { type: 'text/csv;charset=utf-8' });
  const a = el('a'); a.href = URL.createObjectURL(blob);
  a.download = 'chuva-mensal-ana-58204000.csv'; a.click();
  URL.revokeObjectURL(a.href);
}

document.getElementById('btn-csv').addEventListener('click', exportarCSV);
preencherRodape(); ligarImprimir(); carregar();
