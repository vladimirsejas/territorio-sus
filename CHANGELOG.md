# Mudanças

## Não publicado

- Contratos iniciais de correspondência territorial entre versões, com validação contra registros territoriais e testes de equivalência, agregação, desagregação e pesos declarados.\n- Registro imutável de correspondências com IDs únicos, consulta exata e serialização JSON determinística com versão de esquema explícita.

- Contratos de proveniência para fontes e transformações, com serialização JSON.\n- Parâmetros de transformação e resultados profundamente imutáveis, com validação de valores JSON e rejeição de NaN/infinito.\n- Validação do formato SHA-256 opcional em hashes de saída e validação estrita de datas de recuperação.\n- Metadados essenciais ausentes classificados como `NAO_COMPARAVEL`; justificativas não podem liberar comparações sem esses metadados.
- Metadados epidemiológicos explícitos e motor determinístico conservador de comparabilidade.
- Identidade territorial contextual por país, sistema de códigos e versão; validação de referências hierárquicas fornecidas.
- Registro serializável de resultados de comparação.
- Descoberta documentada da fonte oficial DEIS/Chile; adaptador chileno permanece não implementado por falta de validação de esquema e condições de acesso reproduzíveis.
- Empacotamento setuptools por descoberta de pacotes e verificação do CSV territorial no wheel pela CI.

- Validação de entradas dos contratos: datas estritas, períodos com ano válido e listas de textos normalizadas.
- Adaptador SIH e análise regional agora tratam índices duplicados sem cruzar contagens entre linhas.
- Validação explícita de colunas obrigatórias e do parâmetro mínimo da análise regional.
- Comando `hospitais UF ANO`: leitos (CNES), internações por região e grupo de doença (SIH) e
  quimioterapia e radioterapia (SIA), num CSV que a ficha do Mosaico SUS lê.

## 0.3.0

- Filtro por doença: `--doenca` com códigos CID-10 ou faixas, aplicado ao
  diagnóstico principal (`DIAG_PRINC`).
- Vários anos de uma vez (`2022-2024` ou `2022 2024`), somados.
- `--csv` grava também as regiões e os destinos em CSV.
- Sem as opções novas, o resultado é o mesmo da 0.2.0.

## 0.2.0 (14/12/2026)

- Comando `baixar`: busca as internações direto no DataSUS, por estado ou para o
  Brasil inteiro (`BR`), com retomada depois de uma falha.
- A lista das regiões de saúde do país vem no pacote.
- README para quem vai usar, conferência com o TabNet e arquivo de citação.

## 0.1.0

- Atendimento dentro da região, evasão, invasão e destino de quem sai.
- Planilha com contagem do que foi usado e avisos sobre os limites dos dados.
