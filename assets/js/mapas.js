/**
 * Mapas Temáticos: Leaflet com camadas do catálogo, carregadas sob demanda.
 * Popups são montados com textContent (sem innerHTML com dado externo).
 */
import { LAT, LON, fmt, el, buscarJSON, preencherRodape, ligarImprimir } from './comum.js';

const mapa = L.map('mapa', { preferCanvas: true }).setView([LAT, LON], 11);
const positron = L.tileLayer(
  'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
  { attribution: '&copy; OpenStreetMap &copy; CARTO', crossOrigin: true, maxZoom: 19 });
const satelite = L.tileLayer(
  'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
  { attribution: 'Esri World Imagery', crossOrigin: true, maxZoom: 18 });
positron.addTo(mapa);
L.control.layers({ 'CartoDB Positron': positron, 'Satélite (Esri)': satelite }).addTo(mapa);
L.control.scale({ imperial: false }).addTo(mapa);

/** Classes do coroplético de moradores por setor. */
const CLASSES = [
  [0, '#f1eef6', 'até 100'], [100, '#d0d1e6', '100–300'], [300, '#a6bddb', '300–600'],
  [600, '#74a9cf', '600–1.000'], [1000, '#2b8cbe', '1.000–2.000'], [2000, '#045a8d', 'acima de 2.000'],
];

/**
 * Cor do setor conforme moradores.
 * @param {number} moradores total do setor
 * @returns {string} cor hex
 */
function corSetor(moradores) {
  let cor = CLASSES[0][1];
  for (const [limite, c] of CLASSES) if (moradores >= limite) cor = c;
  return cor;
}

/**
 * Popup seguro a partir das propriedades da feição.
 * @param {Object} props propriedades GeoJSON
 * @param {Array<[string,string]>} campos pares [chave, rótulo]
 * @returns {HTMLElement}
 */
function popup(props, campos) {
  const div = el('div');
  for (const [chave, rotulo] of campos) {
    if (props[chave] === undefined) continue;
    const linha = el('div');
    linha.append(el('strong', `${rotulo}: `), document.createTextNode(String(props[chave])));
    div.append(linha);
  }
  return div;
}

/** Estilos e popups por camada do catálogo. */
const DEFINICOES = {
  limite: {
    estilo: () => ({ color: '#12333f', weight: 2, fill: false }),
    campos: [['nome', 'Município'], ['codigo_ibge', 'Código IBGE']],
    legenda: [['#12333f', 'Limite municipal']],
  },
  setores: {
    estilo: f => ({ color: '#666', weight: .4, fillColor: corSetor(f.properties.moradores),
                    fillOpacity: .75 }),
    campos: [['setor', 'Setor censitário'], ['moradores', 'Moradores'],
             ['domicilios', 'Domicílios'], ['area_km2', 'Área (km²)']],
    legenda: CLASSES.map(([, cor, rotulo]) => [cor, `Moradores: ${rotulo}`]),
  },
  rios: {
    estilo: f => f.properties.tipo.includes('>10')
      ? { color: '#08519c', weight: 1, fillColor: '#4292c6', fillOpacity: .8 }
      : { color: '#2171b5', weight: 1.2 },
    campos: [['tipo', 'Tipo'], ['comp_km', 'Comprimento (km)'], ['area_ha', 'Área (ha)']],
    legenda: [['#2171b5', "Cursos d'água (trechos ≥ 0,5 km)"]],
  },
  app: {
    estilo: () => ({ color: '#238b45', weight: .4, fillColor: '#41ab5d', fillOpacity: .45 }),
    campos: [['app_m', 'Faixa de APP (m)'], ['area_ha', 'Área (ha)']],
    legenda: [['#41ab5d', 'APP (polígonos ≥ 5 ha, simplificado)']],
  },
};

const ativas = new Map(); // id -> L.GeoJSON

/**
 * Atualiza a legenda conforme as camadas ligadas.
 * @param {Array} catalogo camadas do catálogo
 */
function atualizarLegenda(catalogo) {
  const alvo = document.getElementById('legenda');
  const itens = [];
  for (const camada of catalogo) {
    if (!ativas.has(camada.id)) continue;
    for (const [cor, rotulo] of DEFINICOES[camada.id]?.legenda ?? []) {
      const linha = el('div');
      const amostra = el('i'); amostra.style.background = cor;
      linha.append(amostra, document.createTextNode(rotulo));
      itens.push(linha);
    }
  }
  alvo.replaceChildren(...(itens.length ? itens : [el('span', 'Nenhuma camada ligada.',
    'text-secondary')]));
}

/** Monta o painel a partir do catálogo e liga/desliga camadas sob demanda. */
async function carregar() {
  let catalogo;
  try {
    catalogo = (await buscarJSON('data/geografia/catalogo-camadas.json')).camadas;
  } catch (e) {
    const erro = document.getElementById('erro');
    erro.textContent = `Não foi possível carregar o catálogo de camadas (${e.message}).`;
    erro.classList.remove('d-none'); return;
  }
  const painel = document.getElementById('painel-camadas');
  for (const camada of catalogo) {
    const div = el('div', '', 'form-check form-switch mb-2');
    const input = el('input', '', 'form-check-input');
    input.type = 'checkbox'; input.id = `camada-${camada.id}`;
    input.checked = Boolean(camada.ligada_por_padrao);
    const rotulo = el('label', camada.nome, 'form-check-label');
    rotulo.htmlFor = input.id;
    const fonte = el('div', camada.fonte, 'text-secondary small ms-4');
    div.append(input, rotulo);
    painel.append(div, fonte);

    const alternar = async () => {
      if (input.checked && !ativas.has(camada.id)) {
        input.disabled = true;
        try {
          const geo = await buscarJSON(camada.arquivo);
          const def = DEFINICOES[camada.id];
          const camadaLeaflet = L.geoJSON(geo, {
            style: def?.estilo,
            onEachFeature: (f, layer) => layer.bindPopup(popup(f.properties, def?.campos ?? [])),
          }).addTo(mapa);
          ativas.set(camada.id, camadaLeaflet);
          if (camada.id === 'limite') mapa.fitBounds(camadaLeaflet.getBounds());
        } catch (e) {
          input.checked = false;
          const erro = document.getElementById('erro');
          erro.textContent = `Falha ao carregar a camada ${camada.nome} (${e.message}).`;
          erro.classList.remove('d-none');
        } finally { input.disabled = false; }
      } else if (!input.checked && ativas.has(camada.id)) {
        mapa.removeLayer(ativas.get(camada.id));
        ativas.delete(camada.id);
      }
      atualizarLegenda(catalogo);
    };
    input.addEventListener('change', alternar);
    if (input.checked) alternar();
  }
  atualizarLegenda(catalogo);
}

document.getElementById('btn-reset').addEventListener('click', () => {
  const limite = ativas.get('limite');
  if (limite) mapa.fitBounds(limite.getBounds());
  else mapa.setView([LAT, LON], 11);
});
preencherRodape(); ligarImprimir(); carregar();
