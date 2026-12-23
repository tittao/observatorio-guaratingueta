/**
 * Simulação de alagamento por proximidade ao curso d'água (triagem).
 * Destaca setores censitários cujo centroide está a até X metros do rio
 * mais próximo (dist_rio_m pré-calculado da hidrografia FBDS) e soma os
 * moradores. Não é modelo hidráulico nem previsão.
 */
import { LAT, LON, fmt, el, buscarJSON, preencherRodape } from './comum.js';

const mapa = L.map('mapa', { preferCanvas: true }).setView([LAT, LON], 11);
L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
  { attribution: '&copy; OpenStreetMap &copy; CARTO', crossOrigin: true, maxZoom: 19 }).addTo(mapa);
L.control.scale({ imperial: false }).addTo(mapa);

let camadaSetores = null;

/**
 * Aplica a faixa de proximidade e atualiza mapa e população exposta.
 * @param {number} faixa metros a partir do curso d'água
 */
function aplicar(faixa) {
  document.getElementById('faixa').textContent = `${fmt(faixa, 0)} m`;
  if (!camadaSetores) return;
  let moradores = 0; let setores = 0;
  camadaSetores.eachLayer(layer => {
    const p = layer.feature.properties;
    const dentro = p.dist_rio_m <= faixa;
    layer.setStyle(dentro
      ? { color: '#9b2c2c', weight: .6, fillColor: '#e53e3e', fillOpacity: .55 }
      : { color: '#a0aec0', weight: .3, fillColor: '#cbd5e0', fillOpacity: .15 });
    if (dentro) { moradores += p.moradores; setores += 1; }
  });
  document.getElementById('pop-atingida').textContent = fmt(moradores, 0);
  document.getElementById('detalhe-atingidos').textContent =
    `${setores} setores com centroide a até ${fmt(faixa, 0)} m de um curso d'água ` +
    `(${fmt(100 * moradores / 118044)}% da população do Censo 2022).`;
}

async function carregar() {
  try {
    const [setores, rios, limite] = await Promise.all([
      buscarJSON('data/geografia/setores.geojson'),
      buscarJSON('data/geografia/rios.geojson'),
      buscarJSON('data/geografia/limite.geojson'),
    ]);
    L.geoJSON(limite, { style: { color: '#12333f', weight: 2, fill: false } }).addTo(mapa);
    camadaSetores = L.geoJSON(setores, {
      onEachFeature: (f, layer) => {
        const div = el('div');
        div.append(el('strong', `Setor ${f.properties.setor}`),
          el('div', `Moradores: ${fmt(f.properties.moradores, 0)}`),
          el('div', `Distância ao rio: ${fmt(f.properties.dist_rio_m, 0)} m`));
        layer.bindPopup(div);
      },
    }).addTo(mapa);
    L.geoJSON(rios, { style: { color: '#2171b5', weight: 1 } }).addTo(mapa);
    aplicar(Number(document.getElementById('slider').value));
  } catch (e) {
    const erro = document.getElementById('erro');
    erro.textContent = `Não foi possível carregar as camadas (${e.message}).`;
    erro.classList.remove('d-none');
  }
}

document.getElementById('slider').addEventListener('input', e => aplicar(Number(e.target.value)));
document.querySelectorAll('.cenario').forEach(b => b.addEventListener('click', () => {
  const slider = document.getElementById('slider');
  slider.value = b.dataset.faixa;
  aplicar(Number(b.dataset.faixa));
}));
preencherRodape(); carregar();
