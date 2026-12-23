/**
 * Central de Relatórios: motor local de texto técnico, referências ABNT,
 * carimbo de emissão, impressão/PDF e copiar texto.
 */
import { fmt, fmtData, MESES, el, buscarJSON, preencherRodape, ligarImprimir } from './comum.js';

let clima = null; let alertas = null; let rios = null;

/** Data de acesso ABNT: "23 dez. 2026" (maio sem ponto). */
function dataABNT() {
  const meses = ['jan.', 'fev.', 'mar.', 'abr.', 'maio', 'jun.',
    'jul.', 'ago.', 'set.', 'out.', 'nov.', 'dez.'];
  const agora = new Date(new Date().toLocaleString('en-US', { timeZone: 'America/Sao_Paulo' }));
  return `${agora.getDate()} ${meses[agora.getMonth()]} ${agora.getFullYear()}`;
}

/** Referências ABNT das fontes usadas. */
function referencias() {
  const acesso = dataABNT();
  return [
    `AGÊNCIA NACIONAL DE ÁGUAS E SANEAMENTO BÁSICO. Telemetria da estação 58204000, rio Paraíba do Sul em Guaratinguetá. Disponível em: https://www.snirh.gov.br/hidroweb/. Acesso em: ${acesso}.`,
    `CLIMATE-DATA.ORG. Clima de Guaratinguetá: normais 1991–2021. Disponível em: https://pt.climate-data.org/america-do-sul/brasil/sao-paulo/guaratingueta-3088/. Acesso em: ${acesso}.`,
    `INSTITUTO NACIONAL DE METEOROLOGIA. Avisos meteorológicos ativos. Disponível em: https://apiprevmet3.inmet.gov.br/avisos/ativos. Acesso em: ${acesso}.`,
    `OPEN-METEO. Weather Forecast API. Disponível em: https://open-meteo.com/en/docs. Acesso em: ${acesso}.`,
  ];
}

/** Monta o documento conforme o tipo escolhido. */
function montar() {
  const tipo = document.getElementById('tipo').value;
  const expediente = document.getElementById('expediente').value.trim();
  const responsavel = document.getElementById('responsavel').value.trim();
  const doc = document.getElementById('documento');
  const chuva = clima.chuva_ana;
  const anoAtual = chuva.anual[chuva.anual.length - 1];
  const normalAnual = clima.normais.reduce((s, n) => s + n.precipitacao_mm, 0);
  const ultimoMes = chuva.mensal[chuva.mensal.length - 1];
  const [anoMes, mesNum] = ultimoMes.mes.split('-').map(Number);
  const paraiba = rios.paraiba_ana[rios.paraiba_ana.length - 1];
  const mottas = rios.mottas_sibh[rios.mottas_sibh.length - 1];

  const titulos = { boletim: 'Boletim do dia', mensal: 'Resumo mensal de chuva',
    ficha: 'Ficha do município' };
  const paragrafos = [];
  if (tipo === 'boletim') {
    paragrafos.push(
      `Em ${fmtData(paraiba.data)}, o rio Paraíba do Sul em Guaratinguetá registrou nível médio de ` +
      `${fmt(paraiba.nivel_cm / 100, 2)} m e vazão média de ${fmt(paraiba.vazao_m3s)} m³/s na estação ` +
      `ANA 58204000. A Barragem dos Mottas estava na cota ${fmt(mottas.cota_m, 2)} m, ` +
      `${fmt(rios.mottas_cota_extravasamento_m - mottas.cota_m, 2)} m abaixo do extravasamento.`,
      alertas.inmet_vigentes.length
        ? `Há ${alertas.inmet_vigentes.length} aviso(s) do INMET vigente(s) para o município: ` +
          alertas.inmet_vigentes.map(a => `${a.descricao} (${a.severidade})`).join('; ') + '.'
        : 'Não há aviso do INMET vigente para o município no snapshot consultado.',
      `O acumulado de chuva de ${anoAtual.ano} soma ${fmt(anoAtual.total_mm)} mm, ` +
      `${fmt(100 * anoAtual.total_mm / normalAnual, 0)}% da normal anual de ${fmt(normalAnual, 0)} mm.`);
  } else if (tipo === 'mensal') {
    const normalMes = clima.normais[mesNum - 1].precipitacao_mm;
    paragrafos.push(
      `Em ${MESES[mesNum - 1]} de ${anoMes}, a estação ANA 58204000 mediu ${fmt(ultimoMes.total_mm)} mm ` +
      `em ${ultimoMes.dias_com_leitura} dias com leitura, contra normal de ${fmt(normalMes, 0)} mm ` +
      `(${fmt(100 * ultimoMes.total_mm / normalMes, 0)}% da normal). Foram ${ultimoMes.dias_chuva} dias ` +
      `com chuva acima de 0,2 mm e maior dia de ${fmt(ultimoMes.maior_dia_mm)} mm.`,
      `No ano de ${anoAtual.ano}, o acumulado é de ${fmt(anoAtual.total_mm)} mm ` +
      `(${fmt(100 * anoAtual.total_mm / normalAnual, 0)}% da normal anual), com ` +
      `${anoAtual.dias_chuva} dias de chuva. O maior dia da série desde 2018 foi ` +
      `${fmtData(chuva.maior_dia_serie.data)}, com ${fmt(chuva.maior_dia_serie.mm)} mm.`,
      'Campo sem leitura na estação é ausência de dado, nunca zero; meses com leitura parcial ' +
      'podem estar subestimados.');
  } else {
    const pop = clima.contexto_municipal.filter(c => c.populacao_estimada_ibge).pop();
    const urbana = Object.fromEntries(clima.mapbiomas_ha['4.2. Urban Area']);
    const alta = clima.ipvs_2022.filter(g => g.grupo.startsWith('Alta') ||
      g.grupo.startsWith('Muito Alta')).reduce((s, g) => s + g.n_pessoas, 0);
    paragrafos.push(
      `Guaratinguetá, SP (código IBGE 3518404), tem população estimada de ` +
      `${fmt(pop.populacao_estimada_ibge, 0)} habitantes em ${pop.ano} e área urbana de ` +
      `${fmt(urbana[2025], 0)} ha em 2025, contra ${fmt(urbana[1985], 0)} ha em 1985 (MapBiomas).`,
      `Pelo IPVS 2022 (SEADE), ${fmt(alta, 0)} pessoas vivem em setores de alta ou muito alta ` +
      'vulnerabilidade social. A normal climatológica é de ' +
      `${fmt(normalAnual, 0)} mm de chuva por ano, com janeiro o mês mais chuvoso.`,
      `A série da estação ANA 58204000 vai de ${chuva.anual[0].ano} a ${anoAtual.ano}; ` +
      `em ${anoAtual.ano} o acumulado é de ${fmt(anoAtual.total_mm)} mm.`);
  }

  const agora = new Date().toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo' });
  const filhos = [
    el('h2', titulos[tipo], 'h4'),
    el('p', 'Observatório de Informações Geográficas e Meteorológicas de Guaratinguetá — ' +
      'Prefeitura de Guaratinguetá, Secretaria de Obras e Serviços Municipais.', 'text-secondary'),
  ];
  if (expediente) filhos.push(el('p', `Expediente/Processo: ${expediente}`));
  if (responsavel) filhos.push(el('p', `Responsável pela emissão: ${responsavel}`));
  paragrafos.forEach(p => filhos.push(el('p', p)));
  filhos.push(el('p', 'Nota: os dados e análises têm caráter de subsídio técnico ao planejamento ' +
    'municipal, não substituindo alertas oficiais da Defesa Civil/CEMADEN nem vistorias técnicas ' +
    'de engenharia em campo.', 'small text-secondary'));
  filhos.push(el('h3', 'Referências', 'h6 mt-4'));
  const lista = el('ul', '', 'small');
  referencias().forEach(r => lista.append(el('li', r)));
  filhos.push(lista);
  filhos.push(el('p', `Emitido em ${agora} | Ferramenta: Observatório de Informações Geográficas ` +
    'e Meteorológicas de Guaratinguetá | Dados tratados pelo motor analítico local (sem IA externa) ' +
    'para a Prefeitura de Guaratinguetá - Secretaria de Obras e Serviços Municipais.',
    'small text-secondary border-top pt-2 mt-3'));
  doc.replaceChildren(...filhos);
}

async function carregar() {
  try {
    [clima, alertas, rios] = await Promise.all([
      buscarJSON('data/clima.json'), buscarJSON('data/alertas.json'),
      buscarJSON('data/rios.json')]);
    montar();
  } catch (e) {
    const erro = document.getElementById('erro');
    erro.textContent = `Não foi possível carregar os dados (${e.message}).`;
    erro.classList.remove('d-none');
  }
}

['tipo', 'expediente', 'responsavel'].forEach(id =>
  document.getElementById(id).addEventListener('input', () => clima && montar()));
document.getElementById('btn-copiar').addEventListener('click', async e => {
  await navigator.clipboard.writeText(document.getElementById('documento').innerText);
  e.currentTarget.textContent = 'Texto copiado';
});
preencherRodape(); ligarImprimir(); carregar();
