# Inspeção da arquitetura e lacunas — Território-SUS

**Branch:** `feat/territorial-correspondence-foundation`  
**Commit de referência:** `511df7a613456f3ebace5d7f1121bb1f0dbf1fdd`  
**Inspeção:** 31/12/2026

## Resultado da inspeção

A arquitetura já contém os módulos centrais de análise SIH/SUS, contratos territoriais, adaptadores, proveniência, metadados epidemiológicos, comparabilidade e resultados auditáveis. Não foi identificada justificativa para criar módulos paralelos com as mesmas responsabilidades.

A CI do commit anterior `197341094c48a4cc44d60c19fdc8adf4033d3503` concluiu com 220 testes aprovados em cada uma das quatro combinações: Ubuntu/Windows e Python 3.10/3.14. A alteração seguinte amplia os casos de atraso inválido do retry e aguarda sua própria CI.

## Inventário funcional

| Área | Implementação existente | Estado observado | Lacuna real |
|---|---|---|---|
| Análise de fluxos SIH | `regioes.py`, `datasus.py`, `dbc.py` | Implementada; testes existentes | Testes sintéticos não substituem reconciliação atual com fonte oficial e downloads reais controlados. |
| Filtro CID-10 | `cid.py` | Implementado; testes existentes | Validar a cobertura de casos limítrofes da tabela SIGTAP/CID usada pelo projeto, sem ampliar o escopo. |
| Resumo hospitalar | `hospitais.py` | Implementado; testes existentes | Fontes e limitações operacionais precisam continuar explícitas; leito cadastrado não equivale a disponibilidade. |
| Contratos territoriais | `contratos.py` | Implementados; testes existentes | A hierarquia valida os registros fornecidos, mas não importa nem certifica cadastros oficiais. |
| Adaptador SIH | `adaptadores.py` | Implementado; testes existentes | Não existe adaptador de outro país com fonte e esquema reproduzíveis confirmados. |
| Proveniência | `proveniencia.py` | Contratos implementados; testes existentes | O hash é validado quanto ao formato, mas não é calculado nem confrontado com arquivo automaticamente. |
| Metadados epidemiológicos | `metadados.py` | Implementados; testes existentes | A completude dos campos não prova validade científica das definições preenchidas. |
| Comparabilidade | `comparabilidade.py` | Motor determinístico implementado; testes existentes | Regras específicas de cada indicador exigem protocolo científico e revisão substantiva. |
| Resultados auditáveis | `resultados.py` | Implementados; testes existentes | Não substituem auditoria externa da fonte ou do método. |
| Correspondência territorial | `territorial/correspondencia.py` e `territorial/registro.py` | Contratos, validação estrutural e serialização implementados; testes ampliados | Não redistribui valores nem calcula interpolação. Não implementar sem definir semântica e método de cada variável. |
| CSV de regiões | `dados/regioes_saude.csv` | Empacotado; integridade estrutural testada | A documentação disponível não identifica suficientemente ato, origem, vigência e versão oficial do arquivo. |

## O que foi preservado

- API pública histórica de análise de regiões, SIH, CID e resumo hospitalar.
- Contratos comuns `Territorio`, `Fluxo`, `Indicador` e avaliação de comparabilidade.
- Interface `AdaptadorNacional` e adaptador concreto `AdaptadorSIH`.
- Contratos de fonte, transformação, metadados e resultado de comparação.
- Estrutura de correspondência territorial e registro JSON versionado.

## Correções e testes acrescentados nesta branch

- Leitura JSON estrita: rejeita chaves duplicadas e constantes NaN/Infinity.
- Validações de correspondência: identidade contextual, tipos de relação, pesos, duplicidade, referências e incompatibilidade de contexto.
- Integridade estrutural do CSV distribuído.
- Testes de falhas de download SIH: retry transitório, arquivo remoto ausente, esgotamento de tentativas, parâmetros inválidos e falha de gravação.
- Validação de parâmetros de retry em `datasus.baixar_arquivo`, incluindo atraso finito e não negativo.

## Pendências que não devem ser resolvidas por suposição

1. **Proveniência oficial do CSV territorial:** localizar e registrar fonte documental, ato, vigência, versão e data de obtenção. Até lá, a integridade estrutural pode ser aprovada, mas a certificação da origem permanece bloqueada.
2. **Redistribuição e interpolação:** definir por variável a direção, unidade, denominador, base dos pesos, tratamento de totais e critérios de validação. Não existe regra universal segura para aplicar a qualquer indicador.
3. **Comparabilidade epidemiológica:** aprovar protocolos por indicador, incluindo numerador, denominador, população, período, unidade do evento, classificação e padronização.
4. **Adaptadores internacionais:** não criar leitor para fonte sem arquivo público concreto, esquema, identificadores territoriais, licença e condições de uso verificáveis.
5. **Validação com dados reais:** os testes unitários e a CI demonstram comportamento de software; reconciliação com TabNet/arquivos oficiais é uma validação de dados separada e deve registrar período, consulta e data.

## Limite desta auditoria

A lista canônica original com a redação dos 127 requisitos não está disponível no material recuperado desta sessão. O arquivo anterior continha descrições reconstruídas, que não podem ser apresentadas como transcrição fiel dos requisitos originais. Por isso, esta inspeção classifica as capacidades e lacunas verificáveis do repositório, mas não atribui aprovação individual aos 127 itens sem a lista-fonte.

## Evidência de CI

- Commit `197341094c48a4cc44d60c19fdc8adf4033d3503`: 220 testes aprovados em Ubuntu/Python 3.10, Ubuntu/Python 3.14, Windows/Python 3.10 e Windows/Python 3.14.
- A CI também instalou o projeto, construiu o wheel, verificou a inclusão do CSV e executou o smoke test do wheel.
- A alteração posterior de cobertura para NaN e infinito negativo está em validação separada; não deve ser declarada aprovada antes da conclusão da CI correspondente.


## Segunda revisão dos testes existentes

A revisão dos próprios testes encontrou duas lacunas de qualidade na suíte:

- O segundo teste de `tests/test_dados_territoriais.py` comparava o tamanho de um conjunto com o tamanho do mesmo conjunto reconstruído. A asserção era tautológica e não detectava defeito. Foi substituída por verificações de coerência entre rótulo de região e UF, unicidade de associação região/UF e contagens do snapshot distribuído (27 UFs e 439 rótulos regionais). Essas contagens descrevem o arquivo empacotado, não certificam sua origem oficial.
- A hierarquia territorial e a cadeia de proveniência tinham regras implementadas sem cobertura específica para identidade duplicada, auto-parentesco, sistema de códigos incompatível, ID de transformação duplicado, colisão de saída com fonte e referência futura fora de ordem. Foram acrescentados testes para esses casos em `tests/test_identidade_resultados.py`.

Os novos testes foram enviados em commits separados para permitir rastreio. As execuções da CI correspondentes ainda estavam enfileiradas na última consulta; portanto, a implementação dos testes está confirmada, mas seu resultado permanece **PENDENTE DE CI**. Nenhuma aprovação foi presumida.


## Terceira revisão: validação de parâmetros DATASUS

A inspeção de `tests/test_datasus.py` revelou que os caminhos normais de download eram testados, mas não havia cobertura para ano fracionário/textual/booleano nem para meses fracionários, booleanos ou fora do intervalo. A implementação anterior podia chegar a uma falha tardia de formatação ou só descobrir o problema depois de iniciar o processamento.

Foi adicionada a função interna `_validar_ano_meses` em `datasus.py`, reutilizada por `baixar_internacoes` e `baixar_brasil`. Ela rejeita entradas inválidas antes de qualquer operação de rede e preserva o comportamento histórico de lista de meses vazia como seleção de todos os meses.

Foram acrescentados testes de regressão para anos inválidos, meses inválidos e validação antecipada no fluxo nacional. Esses testes estão em CI e não devem ser marcados como aprovados até a conclusão dos quatro ambientes.
