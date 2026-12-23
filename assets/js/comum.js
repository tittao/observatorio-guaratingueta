/**
 * Utilitários compartilhados do Observatório de Guaratinguetá.
 * Datas são tratadas em calendário local (America/Sao_Paulo), sem
 * `new Date("AAAA-MM-DD")`, que seria interpretado em UTC e deslocaria o dia.
 */

/** Coordenadas de referência do município. */
export const LAT = -22.8167;
export const LON = -45.1928;

/**
 * Formata número em pt-BR com vírgula decimal.
 * @param {number|null|undefined} v valor
 * @param {number} [casas=1] casas decimais
 * @returns {string} texto formatado ou "—"
 */
export function fmt(v, casas = 1) {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  return Number(v).toLocaleString('pt-BR', {
    minimumFractionDigits: casas, maximumFractionDigits: casas,
  });
}

/**
 * Converte "AAAA-MM-DD" em {ano, mes, dia} sem passar por Date/UTC.
 * @param {string} iso data ISO
 * @returns {{ano:number, mes:number, dia:number}}
 */
export function partesData(iso) {
  const [ano, mes, dia] = iso.slice(0, 10).split('-').map(Number);
  return { ano, mes, dia };
}

/**
 * Formata "AAAA-MM-DD" como DD/MM/AAAA.
 * @param {string} iso data ISO
 * @returns {string}
 */
export function fmtData(iso) {
  const { ano, mes, dia } = partesData(iso);
  return `${String(dia).padStart(2, '0')}/${String(mes).padStart(2, '0')}/${ano}`;
}

/** Nomes dos meses em pt-BR. */
export const MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
  'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];

/**
 * Busca JSON com erro tratado.
 * @param {string} url endereço relativo
 * @returns {Promise<any>}
 */
export async function buscarJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`HTTP ${r.status} em ${url}`);
  return r.json();
}

/**
 * Cria elemento com texto seguro (textContent, sem innerHTML com dado externo).
 * @param {string} tag nome da tag
 * @param {string} [texto] conteúdo textual
 * @param {string} [classe] classes CSS
 * @returns {HTMLElement}
 */
export function el(tag, texto, classe) {
  const e = document.createElement(tag);
  if (texto !== undefined) e.textContent = texto;
  if (classe) e.className = classe;
  return e;
}

/**
 * Preenche o rodapé com a última atualização do snapshot, se existir.
 * @returns {Promise<void>}
 */
export async function preencherRodape() {
  const alvo = document.getElementById('ultima-atualizacao');
  if (!alvo) return;
  try {
    const s = await buscarJSON('data/meteorologia/status-atualizacao.json');
    const d = new Date(s.ultima_atualizacao);
    alvo.textContent = d.toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo' });
  } catch { alvo.textContent = 'indisponível'; }
}

/** Liga o botão de imprimir/PDF (preliminar: window.print). */
export function ligarImprimir() {
  const b = document.getElementById('btn-imprimir');
  if (b) b.addEventListener('click', () => window.print());
}
