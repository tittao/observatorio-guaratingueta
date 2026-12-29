# Dados e fontes

Versão documentada: **v1.15.1 Beta, 29/12/2026**.

O inventário vivo é `data/fontes-registro.json`: cada fonte com órgão, o que
fornece, frequência esperada, link e **data da última atualização**, exibido
na página Metodologia e Fontes com selo de frescor. Este documento explica
as famílias de fontes e as regras de qualidade.

## Famílias

- **Dinâmicas horárias**: avisos INMET, alertas/pluviômetros CEMADEN,
  previsão Open-Meteo (modelo rotulado).
- **Dinâmicas diárias**: ANA (chuva 58204000, Paraíba, Piagui), SP
  Águas/SIBH (Mottas 2D-067, Rio Comprido), ONS (reservatórios), CPTEC/INMET
  (previsão), CETESB (ar), INPE (focos), ERA5 (modelo), ONI/El Niño.
- **Dinâmica mensal**: SAEG, qualidade da água distribuída.
- **Estáticas capturadas**: planos municipais (PMMA, PLANCONs, abastecimento,
  macrodrenagem), DataGEO SP, ACEVP/Mapas do Vale, CNUC/MMA, IBGE (Censo,
  FCU, PIB), SEADE/IPVS, FBDS, IPT/CPRM, ANA/SNIRH, CETESB água, MapBiomas,
  Atlas de Desastres, Defesa Civil SMS.
- **Indicadores municipais (v1.2)**: educação (INEP), saúde (CNES e
  indicadores), assistência social, segurança agregada, emprego/empresas,
  Censo por setor, malha viária/pavimentação, transporte, iluminação, lixo,
  zoneamento, esgoto, nascentes, arborização, fauna/flora, alagamentos
  históricos, raios, ilhas de calor — o que é público entra com proveniência;
  o que não é, entra como lacuna declarada com a rota para obter.
- **Estudos acadêmicos**: rotulados com autor, ano e instituição, separados
  de dado oficial, com citação ABNT.

## Regras de qualidade

1. Todo número publicado carrega fonte, período e cobertura (`meta` nos JSON).
2. Sem leitura é `null`, nunca zero; cobertura declarada junto da soma.
3. Modelo (ERA5, Open-Meteo, normais, potencial de restauração, simulação)
   sempre rotulado como modelo/triagem.
4. Método diferente não se mistura: cobertura vegetal, perdas de água e
   desastres têm medições divergentes apresentadas lado a lado.
5. Estudo não vira fato oficial; OSM é piso colaborativo, não cadastro.
6. Lacuna é declarada com a rota (órgão, arquivo, pedido) — nunca preenchida
   com estimativa disfarçada de dado.
7. Correção externa entra pelo canal público (botão de correção e log de
   IAs para cristoferson@guaratingueta.sp.gov.br), verificada contra a fonte
   antes de publicar.

Detalhe de interpretação para reutilização: [manual-ia.md](../manual-ia.md).
