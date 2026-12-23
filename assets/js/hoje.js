/**
 * Tela "Guaratinguetá Hoje": previsão ao vivo da Open-Meteo Forecast.
 */
import { LAT, LON, fmt, fmtData, el, buscarJSON, preencherRodape, ligarImprimir } from './comum.js';

/** Ícones Bootstrap por código WMO simplificado. */
const ICONES = [
  [[0], 'bi-sun', 'Céu limpo'],
  [[1, 2], 'bi-cloud-sun', 'Parcialmente nublado'],
  [[3], 'bi-cloud', 'Nublado'],
  [[45, 48], 'bi-cloud-fog', 'Nevoeiro'],
  [[51, 53, 55, 56, 57], 'bi-cloud-drizzle', 'Chuvisco'],
  [[61, 63, 65, 66, 67, 80, 81, 82], 'bi-cloud-rain', 'Chuva'],
  [[95, 96, 99], 'bi-cloud-lightning-rain', 'Trovoada'],
];

/**
 * Traduz código WMO em ícone e descrição.
 * @param {number} codigo código WMO
 * @returns {{icone:string, texto:string}}
 */
function condicao(codigo) {
  for (const [codigos, icone, texto] of ICONES) {
    if (codigos.includes(codigo)) return { icone, texto };
  }
  return { icone: 'bi-cloud', texto: 'Condição variável' };
}

/**
 * Classificação operacional simples para serviços externos.
 * @param {number} chuvaHoje mm previstos/acumulados hoje
 * @param {number} prob probabilidade máxima de chuva (%)
 * @param {number} rajada rajada máxima (km/h)
 * @returns {{rotulo:string, classe:string}}
 */
function classificar(chuvaHoje, prob, rajada) {
  if (chuvaHoje >= 20 || rajada >= 60) return { rotulo: 'Crítico', classe: 'text-bg-danger' };
  if (chuvaHoje >= 5 || prob >= 70 || rajada >= 40) return { rotulo: 'Atenção', classe: 'text-bg-warning' };
  return { rotulo: 'Favorável', classe: 'text-bg-success' };
}

/** URL da Open-Meteo Forecast com as variáveis da tela. */
function urlPrevisao() {
  const p = new URLSearchParams({
    latitude: LAT, longitude: LON, timezone: 'America/Sao_Paulo',
    current: 'temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m,wind_direction_10m,wind_gusts_10m,pressure_msl,cloud_cover',
    hourly: 'temperature_2m,apparent_temperature,precipitation,precipitation_probability,weather_code,wind_speed_10m',
    daily: 'weather_code,temperature_2m_max,temperature_2m_min,apparent_temperature_max,apparent_temperature_min,precipitation_sum,precipitation_probability_max,uv_index_max,sunrise,sunset,sunshine_duration,wind_speed_10m_max,wind_gusts_10m_max',
    forecast_days: '7',
  });
  return `https://api.open-meteo.com/v1/forecast?${p}`;
}

let grafico = null;

/** Busca a previsão e preenche a tela. */
async function carregar() {
  const erro = document.getElementById('erro');
  erro.classList.add('d-none');
  try {
    const d = await buscarJSON(urlPrevisao());
    const hoje = d.daily.time[0];
    document.getElementById('data-hoje').textContent = fmtData(hoje);
    const c = condicao(d.current.weather_code);
    document.getElementById('icone-agora').className = `bi ${c.icone}`;
    document.getElementById('condicao-agora').textContent = c.texto;
    document.getElementById('temp-agora').textContent = fmt(d.current.temperature_2m);
    document.getElementById('sensacao').textContent = fmt(d.current.apparent_temperature);
    document.getElementById('maxmin').textContent =
      `${fmt(d.daily.temperature_2m_max[0])} °C / ${fmt(d.daily.temperature_2m_min[0])} °C`;
    document.getElementById('chuva-hoje').textContent = fmt(d.daily.precipitation_sum[0]);
    document.getElementById('prob-chuva').textContent =
      `${fmt(d.daily.precipitation_probability_max[0], 0)}%`;
    const cl = classificar(d.daily.precipitation_sum[0],
      d.daily.precipitation_probability_max[0] ?? 0, d.daily.wind_gusts_10m_max[0] ?? 0);
    const badge = document.getElementById('classificacao');
    badge.textContent = cl.rotulo;
    badge.className = `badge badge-op ${cl.classe}`;

    // Horas de hoje (00h–23h locais, como devolvidas pela API no fuso pedido).
    const idx = d.hourly.time.map((t, i) => [t, i]).filter(([t]) => t.startsWith(hoje));
    const rotulos = idx.map(([t]) => t.slice(11, 16));
    const temps = idx.map(([, i]) => d.hourly.temperature_2m[i]);
    const chuvas = idx.map(([, i]) => d.hourly.precipitation[i]);
    if (grafico) grafico.destroy();
    grafico = new Chart(document.getElementById('grafico-horas'), {
      data: { labels: rotulos, datasets: [
        { type: 'bar', label: 'Chuva (mm)', data: chuvas, yAxisID: 'y1',
          backgroundColor: 'rgba(29,78,95,.45)' },
        { type: 'line', label: 'Temperatura (°C)', data: temps, yAxisID: 'y',
          borderColor: '#c05621', tension: .3, pointRadius: 0 },
      ] },
      options: { responsive: true, interaction: { mode: 'index' },
        scales: { y: { title: { display: true, text: '°C' } },
                  y1: { position: 'right', grid: { drawOnChartArea: false },
                        title: { display: true, text: 'mm' } } } },
    });
    const faixa = document.getElementById('faixa-horas');
    faixa.replaceChildren(...idx.map(([t, i]) => {
      const div = el('div', '', 'hora');
      div.append(el('div', t.slice(11, 16), 'text-secondary'),
        el('div', `${fmt(d.hourly.temperature_2m[i], 0)}°`),
        el('div', `${fmt(d.hourly.precipitation[i])} mm`, 'text-secondary'));
      return div;
    }));

    // Cards de variáveis do dia.
    const uv = d.daily.uv_index_max[0];
    const cards = [
      ['Umidade relativa', `${fmt(d.current.relative_humidity_2m, 0)}%`],
      ['Vento agora', `${fmt(d.current.wind_speed_10m, 0)} km/h`],
      ['Rajadas hoje (máx.)', `${fmt(d.daily.wind_gusts_10m_max[0], 0)} km/h`],
      ['Pressão (nível do mar)', `${fmt(d.current.pressure_msl, 0)} hPa`],
      ['Nebulosidade', `${fmt(d.current.cloud_cover, 0)}%`],
      ['UV máximo hoje', `${fmt(uv)}${uv >= 8 ? ' (muito alto)' : uv >= 6 ? ' (alto)' : ''}`],
      ['Nascer / pôr do sol', `${d.daily.sunrise[0].slice(11, 16)} / ${d.daily.sunset[0].slice(11, 16)}`],
      ['Horas de sol hoje', `${fmt(d.daily.sunshine_duration[0] / 3600)} h`],
    ];
    document.getElementById('cards-dia').replaceChildren(...cards.map(([titulo, valor]) => {
      const col = el('div', '', 'col-6 col-md-3');
      const card = el('div', '', 'card h-100'); const body = el('div', '', 'card-body');
      body.append(el('div', titulo, 'card-titulo'), el('div', valor, 'valor-medio'));
      card.append(body); col.append(card); return col;
    }));

    // Previsão de 7 dias.
    document.getElementById('previsao-7').replaceChildren(...d.daily.time.map((data, i) => {
      const col = el('div', '', 'col-6 col-md-4 col-xl');
      const card = el('div', '', 'card h-100'); const body = el('div', '', 'card-body text-center');
      const ic = el('i', '', `bi ${condicao(d.daily.weather_code[i]).icone}`);
      ic.style.fontSize = '1.8rem';
      body.append(el('div', fmtData(data), 'card-titulo'), ic,
        el('div', `${fmt(d.daily.temperature_2m_max[i], 0)}° / ${fmt(d.daily.temperature_2m_min[i], 0)}°`, 'valor-medio'),
        el('div', `${fmt(d.daily.precipitation_sum[i])} mm · ${fmt(d.daily.precipitation_probability_max[i], 0)}%`,
          'text-secondary small'));
      card.append(body); col.append(card); return col;
    }));
  } catch (e) {
    erro.textContent = `Não foi possível buscar a previsão ao vivo (${e.message}). ` +
      'Verifique a conexão e tente “Atualizar ao vivo”.';
    erro.classList.remove('d-none');
  }
}

/** Alerta se o snapshot da base tiver mais de 8 horas. */
async function verificarAtraso() {
  try {
    const s = await buscarJSON('data/meteorologia/status-atualizacao.json');
    const horas = (Date.now() - new Date(s.ultima_atualizacao).getTime()) / 3600000;
    if (horas > 8) {
      const a = document.getElementById('alerta-atraso');
      a.textContent = `A base automática está há ${fmt(horas, 0)} horas sem atualizar ` +
        '(janelas previstas: 06h, 11h e 16h). Os dados abaixo são consultados ao vivo.';
      a.classList.remove('d-none');
    }
  } catch { /* snapshot ausente: a tela ao vivo continua funcional */ }
}

document.getElementById('btn-ao-vivo').addEventListener('click', carregar);
preencherRodape(); ligarImprimir(); verificarAtraso(); carregar();
