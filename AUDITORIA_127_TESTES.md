# Auditoria dos 127 requisitos — estado verificável

**Branch:** `feat/territorial-correspondence-foundation`  
**Commit da execução de validação:** `eab137fdd154045c403bfeafe329c1a7ecaa52db` (run 274)
**Data:** 31/12/2026

## Aviso de integridade

Este arquivo substitui a matriz reconstruída anteriormente. A redação original e completa dos 127 requisitos não foi recuperada no contexto disponível. Portanto, não é tecnicamente correto manter 127 descrições presumidas nem atribuir PASSOU individualmente a requisitos cujo texto-fonte não está disponível.

A classificação abaixo é por capacidade verificável do repositório. Ela **não equivale** a uma aprovação item a item dos 127 requisitos originais.

## Classificação por capacidade

| Área | Classificação | Evidência / motivo |
|---|---|---|
| Análise de fluxos SIH/SUS | IMPLEMENTADA E TESTADA | Módulos históricos preservados; testes existentes e CI aprovada. |
| Filtro CID-10 | IMPLEMENTADO E TESTADO | Implementação e testes existentes. |
| Resumo hospitalar | IMPLEMENTADO E TESTADO | Implementação e testes existentes; limitações operacionais documentadas. |
| Contratos territoriais e hierarquia | IMPLEMENTADOS E TESTADOS | Contratos e validação estrutural; não certificam fonte externa. |
| Correspondência territorial | IMPLEMENTADA PARCIALMENTE | Registro, validação estrutural e operações numéricas conservadoras implementados; adequação metodológica dos pesos continua dependente de protocolo por indicador. |
| Registro e serialização JSON | IMPLEMENTADOS E TESTADOS | Esquema versão 1, roundtrip, rejeição de estrutura inválida, chaves duplicadas e constantes não permitidas. |
| Proveniência | IMPLEMENTADA E TESTADA | Fontes, transformações e vínculo verificável fonte→transformação→correspondência territorial; autenticidade documental externa continua dependendo da evidência original. |
| Metadados epidemiológicos | IMPLEMENTADOS E TESTADOS | Campos textuais, códigos de país, normalização e identificação de ausências; não certifica validade científica das definições. |
| Motor de comparabilidade | IMPLEMENTADO E TESTADO | Regras determinísticas, bloqueio de incompatibilidades essenciais e exigência de transformações rastreadas para restrições territoriais/nacionais e metodológicas; protocolo científico específico continua necessário. |
| Resultados auditáveis | IMPLEMENTADOS E TESTADOS | Encadeamento de fontes/transformações e registro de limitações. |
| Adaptadores internacionais | IMPLEMENTADO PARA CHILE/DEIS | Adaptador de egresos por comuna de residência validado com o arquivo oficial DEIS 2022; preserva códigos DPA, faixa etária e causa externa sem inventar comuna de atendimento. Outros anos e países ainda não integrados. |
| CSV territorial empacotado | RECONCILIADA COM EXCEÇÃO DOCUMENTADA | Reconstruído do recurso oficial do Ministério da Saúde; manifesto SHA-256, sincronização automatizada, 5.571 municípios (5.570 da extração oficial e o complemento 510183 oriundo da tabela main), 27 UFs e 439 regiões; o código 530000 não é incluído. Vigência histórica deve ser tratada por versão. |
| Instalação e compatibilidade | PASSOU NA CI | Ubuntu e Windows, Python 3.10 e 3.14; instalação, wheel, smoke test e pytest. |
| Validação DEIS 2022 com dados reais | VALIDADA EM CI | Arquivo oficial completo (1.597.118 linhas) percorrido; esquema e domínios auditados em todas as linhas; 2.000 registros reais adaptados em amostra estratificada. SHA-256 registrado em `docs/COMPARABILIDADE.md`. Outras versões anuais não estão validadas. |
| Operações numéricas de correspondência | IMPLEMENTADAS COM LIMITES | Agregação aditiva e redistribuição ponderada com conservação de totais e validação de pesos implementadas; seleção/estimação de pesos e aplicação a taxas continuam dependentes de fundamentação científica. |

## Evidência de execução

A execução histórica do commit `eab137fdd154045c403bfeafe329c1a7ecaa52db` concluiu com sucesso nos quatro ambientes. Ela antecede as correções desta revisão e não valida o estado atual:

| Ambiente | Resultado |
|---|---:|
| Ubuntu — Python 3.10 | 297 passed |
| Ubuntu — Python 3.14 | 297 passed |
| Windows — Python 3.10 | 297 passed |
| Windows — Python 3.14 | 297 passed |

Nos quatro ambientes, a pipeline instalou o pacote, construiu o wheel, verificou a inclusão do CSV territorial e do manifesto de proveniência, executou o smoke test do wheel e rodou a suíte completa.

A mesma execução histórica baixou o ZIP oficial DEIS 2022, verificou o SHA-256, percorreu as 1.597.118 linhas e adaptou 2.000 registros reais (1.000 com ano explícito e 1.000 com ano não informado). Na revisão atual, a inspeção DEIS 2022 e a adaptação da amostra de 2.000 registros concluíram com sucesso no workflow CI nº 327 (commit `068f1f69f47ccc5a7d49dc55786ce09d8785e204`).

Execução do GitHub Actions: https://github.com/vladimirsejas/territorio-sus/actions/runs/52922176292

## Verificação de duplicações nos testes

A contagem anterior era de 185 funções declaradas e 297 casos aprovados na execução documentada. Nesta revisão foram acrescentadas onze funções de teste, incluindo casos parametrizados para origens sem vínculo, diferenças metodológicas e sentinelas textuais DEIS. A contagem atual é de 195 funções declaradas e **311 casos coletados e aprovados**. A execução do workflow CI nº 327 (commit `068f1f69f47ccc5a7d49dc55786ce09d8785e204`) confirmou `311 passed` em Ubuntu Python 3.10, Ubuntu Python 3.14, Windows Python 3.10 e Windows Python 3.14.

Com o suporte ao Equador foram acrescentadas onze funções de teste em `tests/test_equador.py` (dados sintéticos): **206 funções declaradas e 327 casos aprovados** localmente.

A varredura por nomes não prova, isoladamente, ausência de redundância semântica. Os casos adicionados nesta revisão foram comparados com os testes existentes: validam entradas inválidas de metadados, normalização de país, validação de ano antes da leitura do parcial, integridade do checkpoint nacional e equivalência entre meses ausentes/vazios e o ano completo. Não foram identificados casos idênticos que justificassem apagar testes.
## Proveniência territorial e comparabilidade nesta revisão

Foi acrescentado `ProvenienciaCorrespondencia` e `validar_proveniencia_correspondencia`, ligando uma correspondência territorial a uma fonte e a uma transformação rastreada. A validação verifica IDs, cadeia de entradas e saída da transformação. O motor de comparabilidade exige operações explícitas para autorizar diferenças de país, versão territorial, padronização etária, tipo de taxa, método e critérios de inclusão/exclusão; justificativa textual isolada não é suficiente. A fábrica de resultados utiliza as operações das transformações registradas para aplicar o bloqueio. Foram acrescentados testes positivos e negativos para proveniência, autorização e bloqueio.

## Implementação numérica nesta revisão

Foram adicionadas `agregar_valores`, `redistribuir_valores` e `aplicar_correspondencia` ao módulo existente `territorio_sus.territorial.correspondencia`, com exportação pela API pública. A agregação soma quantidades aditivas; a redistribuição exige pesos explícitos por origem somando 1 e preserva os totais. Foram adicionados testes para agregação, redistribuição, acumulação em destinos, pesos inválidos, valores ausentes, valores de origem sem vínculo em todas as operações e equivalência. Essas funções não estimam pesos nem autorizam o uso direto em taxas, proporções ou médias.

O adaptador Chile/DEIS foi confrontado com o ZIP oficial de 2022. A CI percorreu todas as 1.597.118 linhas para validar esquema, ano, códigos territoriais e domínios; em seguida adaptou 2.000 registros reais em amostra estratificada. Os 39.569 registros sem ano explícito permanecem com `year=None`; não recebem imputação pelo nome do arquivo. Não há suporte integral à América Latina.

## O que impede a aprovação integral

1. **Texto-fonte dos 127 requisitos:** sem a lista original, não é possível fazer rastreabilidade individual honesta.
2. **Cobertura temporal e geográfica:** a validação real cobre o arquivo DEIS 2022. Outros anos, países e fontes ainda exigem inspeção de esquema, domínio, licença e semântica.
3. **Correspondência numérica:** agregação aditiva e redistribuição ponderada estão implementadas; a escolha dos pesos e o uso em taxas, proporções e médias exigem método específico por variável.
4. **Fundamentação metodológica:** somas de pesos, denominadores e métodos dependem da variável e do estimando; não devem ser inventados.
5. **Validação externa:** testes de software não substituem reconciliação com extrações oficiais e protocolos de validação de dados.

## Próximo critério de encerramento

A auditoria individual dos 127 itens só poderá ser fechada quando a lista original for anexada ou recuperada. Cada linha deverá apontar para implementação, teste específico, resultado de CI e, quando aplicável, fonte/metodologia. Até lá, este documento registra o estado verificável sem fabricar requisitos nem aprovações.

## Inspeção de fontes latino-americanas

Foi acrescentado o job `inspecao-fontes-latam`, que guarda um artefato `inspecao-fontes-latam` com o estado de inspeção por país e não interrompe a verificação dos demais países quando uma fonte falha. Na execução CI nº 327: Equador não pôde ser baixado (HTTP 403 no portal CKAN e HTTP 503 no espelho); México não pôde ser inspecionado por falha de validação TLS no host DGIS; Colômbia foi inspecionada e considerada não elegível porque o conjunto público contém somente dados agregados por departamento/município, ano, tipo de atendimento e diagnóstico. Esses países não foram declarados implementados.

A cobertura e os motivos de não integração de Argentina, Bolívia, Chile, Colômbia, Costa Rica, Cuba, El Salvador, Equador, Guatemala, Haiti, Honduras, México, Nicarágua, Panamá, Paraguai, Peru, República Dominicana, Uruguai e Venezuela estão documentados em `docs/COBERTURA_LATINOAMERICANA.md`. O Brasil permanece como único adaptador validado de fluxo residência × local de internação. O adaptador chileno DEIS continua limitado à análise por residência: a base pública validada não contém localidade do estabelecimento.
