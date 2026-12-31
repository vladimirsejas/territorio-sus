# Mudanças

## 0.5.0 (31/12/2026)

- México (SAEH, Secretaría de Salud 2008–2024): comando `mexico`, leitura do ZIP do INSP em blocos, fluxos entre estados, filtros de ano e CID-10, e residência sem estado mexicano contada à parte. Cálculo conferido com as contagens do arquivo inteiro; o comando ainda não foi executado direto no ZIP completo.

## 0.4.0 (31/12/2026)

Mudanças de comportamento: a tabela territorial passa a ter 5.571 municípios (o código 530000 saiu) e comparações entre países exigem também a revisão do contexto nacional.

- Equador (INEC): comando `equador`, leitura do ZIP oficial em blocos, fluxos residência × hospital por província ou cantão (DPA 2025), filtros de ano e CID-10, e residência no exterior contada à parte. Esquema conferido no arquivo e no dicionário de 2025 (1.146.181 registros).
- Tabela territorial reconciliada com 5.571 municípios: complemento explícito de Boa Esperança do Norte (510183, MT) proveniente da tabela da branch main; código 530000 excluído; nomes regionais recuperados sem alteração de acentos e numerais romanos a partir de arquivo versionado.
- Motor de correspondência numérica rejeita valores de origem sem vínculo em agregação, redistribuição e equivalência.
- Resultados de comparação validam períodos e referências dos indicadores contra os metadados/avaliação; harmonização territorial exige consumir fonte de indicador comparado.
- Diferenças em método e critérios de inclusão/exclusão exigem transformação metodológica registrada; sentinela textual `*` do DEIS é normalizada para `None`.
- Workflow identifica corretamente a amostra de 2.000 registros DEIS e mantém a inspeção DEIS ativa em pushes na main.
- Auditoria DEIS compara DIAG2 com o mesmo normalizador textual do adaptador, preservando a interpretação de `*` como valor ausente.

- Contratos iniciais de correspondência territorial entre versões, com validação contra registros territoriais e testes de equivalência, agregação, desagregação e pesos declarados.
- Registro imutável de correspondências com IDs únicos, consulta exata e serialização JSON determinística com versão de esquema explícita.

- Contratos de proveniência para fontes e transformações, com serialização JSON.
- Parâmetros de transformação e resultados profundamente imutáveis, com validação de valores JSON e rejeição de NaN/infinito.
- Validação do formato SHA-256 opcional em hashes de saída e validação estrita de datas de recuperação.
- Metadados essenciais ausentes classificados como `NAO_COMPARAVEL`; justificativas não podem liberar comparações sem esses metadados.
- Metadados epidemiológicos explícitos e motor determinístico conservador de comparabilidade.
- Identidade territorial contextual por país, sistema de códigos e versão; validação de referências hierárquicas fornecidas.
- Registro serializável de resultados de comparação.
- Adaptador DEIS/Chile implementado para egresos por comuna de residência; esquema do arquivo oficial de 2022 verificado no ZIP e dicionário publicados. CI percorre 1.597.118 linhas e adapta amostra real de 2.000 registros; outros anos e países continuam sem validação.
- `DIAG2` do DEIS preservado como causa externa; `GRUPO_EDAD` mantido como faixa categórica; ano e região não informados não são imputados.
- Tabela de regiões de saúde reconstruída a partir do recurso oficial do Ministério da Saúde, com manifesto SHA-256 e sincronização automatizada.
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

- Pesquisa de fontes oficiais de egresos hospitalarios na América Latina documentada em `docs/COBERTURA_LATINOAMERICANA.md`. Brasil permanece como único adaptador validado para fluxo residência × local de internação nesta revisão; Equador e México aguardam confirmação automatizada dos arquivos oficiais reais (codificação, separador, esquema e licença). Colômbia e demais países pesquisados foram recusados quando os dados abertos disponíveis são agregados ou não expõem as duas geografias.
- CI passou a inspecionar metadados e arquivos oficiais candidatos do Equador e México; a inspeção registra falhas de acesso sem transformar arquivos não validados.
