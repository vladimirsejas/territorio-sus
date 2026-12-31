# Auditoria dos 127 requisitos — estado verificável

**Branch:** `feat/territorial-correspondence-foundation`  
**Último commit com CI integralmente aprovado nesta auditoria:** `197341094c48a4cc44d60c19fdc8adf4033d3503`  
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
| Correspondência territorial | IMPLEMENTADA PARCIALMENTE | Registro e validação estrutural implementados; redistribuição e interpolação numérica não implementadas. |
| Registro e serialização JSON | IMPLEMENTADOS E TESTADOS | Esquema versão 1, roundtrip, rejeição de estrutura inválida, chaves duplicadas e constantes não permitidas. |
| Proveniência | IMPLEMENTADA E TESTADA PARCIALMENTE | Fontes e transformações registradas; hash tem formato validado, mas não é calculado/verificado contra o arquivo. |
| Metadados epidemiológicos | IMPLEMENTADOS E TESTADOS | Contrato de campos e identificação de ausências; não certifica validade científica dos metadados. |
| Motor de comparabilidade | IMPLEMENTADO E TESTADO | Regras determinísticas e conservadoras; avaliação científica específica permanece necessária. |
| Resultados auditáveis | IMPLEMENTADOS E TESTADOS | Encadeamento de fontes/transformações e registro de limitações. |
| Adaptadores internacionais | NÃO IMPLEMENTADOS | Fonte concreta, esquema, licença e identificadores territoriais reproduzíveis não foram confirmados para o adaptador DEIS/Chile. |
| CSV territorial empacotado | INTEGRIDADE ESTRUTURAL TESTADA | CSV incluído no wheel e validado estruturalmente; proveniência oficial e vigência não certificadas. |
| Instalação e compatibilidade | PASSOU NA CI | Ubuntu e Windows, Python 3.10 e 3.14; instalação, wheel, smoke test e pytest. |
| Reconciliação com dados oficiais atuais | NÃO COMPROVADA NESTA CI | Requer protocolo de consulta, período, extração e comparação com fonte oficial. |
| Métodos de redistribuição/interpolação | DEPENDEM DE FUNDAMENTAÇÃO | Pesos e regras variam conforme variável, denominador, direção e objetivo; não há regra universal segura. |

## Evidência de execução

A execução do commit `197341094c48a4cc44d60c19fdc8adf4033d3503` concluiu com:

| Ambiente | Resultado |
|---|---:|
| Ubuntu — Python 3.10 | 220 passed |
| Ubuntu — Python 3.14 | 220 passed |
| Windows — Python 3.10 | 220 passed |
| Windows — Python 3.14 | 220 passed |

Em todos os ambientes, a pipeline também instalou o pacote, construiu o wheel, verificou a presença de `territorio_sus/dados/regioes_saude.csv` no artefato e executou `tests/smoke_installed_wheel.py`.

A alteração posterior de testes para atraso de retry NaN e infinito negativo foi enviada em commit separado e sua CI deve ser consultada antes de ser considerada aprovada.

## O que impede a aprovação integral

1. **Texto-fonte dos 127 requisitos:** sem a lista original, não é possível fazer rastreabilidade individual honesta.
2. **Proveniência territorial:** falta documentação verificável da fonte oficial, ato, vigência e versão do CSV distribuído.
3. **Correspondência numérica:** os contratos representam e validam relações, mas não aplicam redistribuição/interpolação.
4. **Fundamentação metodológica:** somas de pesos, denominadores e métodos dependem da variável e do estimando; não devem ser inventados.
5. **Validação externa:** testes de software não substituem reconciliação com extrações oficiais e protocolos de validação de dados.

## Próximo critério de encerramento

A auditoria individual dos 127 itens só poderá ser fechada quando a lista original for anexada ou recuperada. Cada linha deverá apontar para implementação, teste específico, resultado de CI e, quando aplicável, fonte/metodologia. Até lá, este documento registra o estado verificável sem fabricar requisitos nem aprovações.
