# Auditoria dos 127 requisitos — estado verificável

**Branch:** `feat/territorial-correspondence-foundation`  
**Commit com proveniência oficial, adaptador DEIS e CI integralmente aprovada: `bb9acaf1cc4abe51bf84d20561d1a003e5cc7b3f`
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
| Adaptadores internacionais | IMPLEMENTADO PARA CHILE/DEIS | Adaptador de egresos hospitalarios por comuna de residência, com códigos DPA preservados e campos documentados; não inventa comuna de atendimento. Outros países ainda não integrados. |
| CSV territorial empacotado | PROVENIÊNCIA OFICIAL CERTIFICADA | Reconstruído do recurso oficial do Ministério da Saúde; manifesto SHA-256, sincronização automatizada, 5.570 municípios, 27 UFs e 439 regiões. Vigência histórica deve ser tratada por versão. |
| Instalação e compatibilidade | PASSOU NA CI | Ubuntu e Windows, Python 3.10 e 3.14; instalação, wheel, smoke test e pytest. |
| Reconciliação com dados oficiais atuais | NÃO COMPROVADA NESTA CI | Requer protocolo de consulta, período, extração e comparação com fonte oficial. |
| Operações numéricas de correspondência | IMPLEMENTADAS COM LIMITES | Agregação aditiva e redistribuição ponderada com conservação de totais e validação de pesos implementadas; seleção/estimação de pesos e aplicação a taxas continuam dependentes de fundamentação científica. |

## Evidência de execução

A execução do commit `a357cec3d4d2f18d3378d881ec1e164a2008bda4` concluiu com sucesso nos quatro ambientes:

| Ambiente | Resultado |
|---|---:|
| Ubuntu — Python 3.10 | 292 passed |
| Ubuntu — Python 3.14 | 292 passed |
| Windows — Python 3.10 | 292 passed |
| Windows — Python 3.14 | 292 passed |

Nos quatro ambientes, a pipeline também instalou o pacote, construiu o wheel, verificou a presença de `territorio_sus/dados/regioes_saude.csv` no artefato e executou `tests/smoke_installed_wheel.py`.

Execução do GitHub Actions: https://github.com/vladimirsejas/territorio-sus/actions/runs/52917991928

## Verificação de duplicações nos testes

Foi feita varredura dos 18 arquivos Python da pasta `tests/`. Foram encontradas 180 funções de teste declaradas e nenhum nome de função duplicado entre arquivos ou dentro do mesmo arquivo. A contagem de 255 aprovações do pytest é maior porque testes parametrizados executam múltiplos casos.

A varredura por nomes não prova, isoladamente, ausência de redundância semântica. Os casos adicionados nesta revisão foram comparados com os testes existentes: validam entradas inválidas de metadados, normalização de país, validação de ano antes da leitura do parcial, integridade do checkpoint nacional e equivalência entre meses ausentes/vazios e o ano completo. Não foram identificados casos idênticos que justificassem apagar testes.
## Proveniência territorial e comparabilidade nesta revisão\n\nFoi acrescentado `ProvenienciaCorrespondencia` e `validar_proveniencia_correspondencia`, ligando uma correspondência territorial a uma fonte e a uma transformação rastreada. A validação verifica IDs, cadeia de entradas e saída da transformação. O motor de comparabilidade passou a exigir operações explícitas para autorizar diferenças de país, versão territorial, padronização etária e tipo de taxa; justificativa textual isolada não é suficiente. A fábrica de resultados utiliza as operações das transformações registradas para aplicar o bloqueio. Foram acrescentados testes positivos e negativos para proveniência, autorização e bloqueio.\n\n## Implementação numérica nesta revisão\n\nForam adicionadas `agregar_valores`, `redistribuir_valores` e `aplicar_correspondencia` ao módulo existente `territorio_sus.territorial.correspondencia`, com exportação pela API pública. A agregação soma quantidades aditivas; a redistribuição exige pesos explícitos por origem somando 1 e preserva os totais. Foram adicionados testes para agregação, redistribuição, acumulação em destinos, pesos inválidos, valores ausentes e equivalência. Essas funções não estimam pesos nem autorizam o uso direto em taxas, proporções ou médias.\n\nO adaptador Chile/DEIS está implementado como leitor de DataFrame para egresos por comuna de residência. Os testes unitários usam dados sintéticos; a ingestão e validação do ZIP oficial DEIS 2022 ainda não estavam comprovadas no momento desta auditoria. Não há suporte integral à América Latina.\n\n## O que impede a aprovação integral

1. **Texto-fonte dos 127 requisitos:** sem a lista original, não é possível fazer rastreabilidade individual honesta.
2. **Validação DEIS com dados reais:** o adaptador precisa ser confrontado com o esquema efetivo do ZIP oficial, sem presumir que a documentação e o arquivo anual coincidam.
3. **Correspondência numérica:** agregação aditiva e redistribuição ponderada estão implementadas; a escolha dos pesos e o uso em taxas, proporções e médias exigem método específico por variável.
4. **Fundamentação metodológica:** somas de pesos, denominadores e métodos dependem da variável e do estimando; não devem ser inventados.
5. **Validação externa:** testes de software não substituem reconciliação com extrações oficiais e protocolos de validação de dados.

## Próximo critério de encerramento

A auditoria individual dos 127 itens só poderá ser fechada quando a lista original for anexada ou recuperada. Cada linha deverá apontar para implementação, teste específico, resultado de CI e, quando aplicável, fonte/metodologia. Até lá, este documento registra o estado verificável sem fabricar requisitos nem aprovações.
