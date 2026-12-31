# Inspeção da arquitetura e lacunas — Território-SUS

**Branch:** `feat/territorial-correspondence-foundation`  
**Commit de referência com CI integralmente aprovada:** `a357cec3d4d2f18d3378d881ec1e164a2008bda4`  
**Inspeção:** 31/12/2026

## Resultado da inspeção

A arquitetura já contém os módulos centrais de análise SIH/SUS, contratos territoriais, adaptadores, proveniência, metadados epidemiológicos, comparabilidade e resultados auditáveis. Não foi identificada justificativa para criar módulos paralelos com as mesmas responsabilidades.

A CI do commit de referência `a357cec3d4d2f18d3378d881ec1e164a2008bda4` concluiu com **255 testes aprovados em cada uma das quatro combinações**: Ubuntu/Python 3.10, Ubuntu/Python 3.14, Windows/Python 3.10 e Windows/Python 3.14. A pipeline também validou instalação, wheel, inclusão do CSV territorial e smoke test do wheel.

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

## Evidência de CI — atualização de 31/12/2026

A CI do commit `a357cec3d4d2f18d3378d881ec1e164a2008bda4` concluiu com sucesso nos quatro ambientes: Ubuntu/Python 3.10, Ubuntu/Python 3.14, Windows/Python 3.10 e Windows/Python 3.14. Cada ambiente instalou o pacote, construiu o wheel, verificou a inclusão de `dados/regioes_saude.csv`, executou o smoke test do wheel e concluiu `python -m pytest -q` com 255 testes aprovados.

Execução: https://github.com/vladimirsejas/territorio-sus/actions/runs/52913786221

A varredura dos 18 arquivos de teste identificou 178 funções de teste declaradas, sem nomes duplicados. Os 255 casos executados incluem expansões de testes parametrizados. A ausência de nomes repetidos não é apresentada como prova absoluta de ausência de redundância semântica.

## Quarta revisão: qualidade adicional dos contratos e dos testes

Foram acrescentadas validações aos metadados epidemiológicos: campos textuais agora rejeitam tipos diferentes de texto e strings vazias; códigos de país são normalizados para maiúsculas e devem conter duas letras ASCII. Campos opcionais podem continuar como `None`, enquanto a função `ausentes()` mantém a identificação de metadados essenciais ausentes.

Foram acrescentados testes para entradas não textuais, campos vazios, códigos de país inválidos, normalização de espaços e códigos em minúsculas, além de campos opcionais ausentes.

No DATASUS, foram acrescentados testes para garantir que `baixar_brasil` rejeita anos inválidos antes de ler um arquivo parcial ou iniciar o processamento dos estados. Também foi testada a semântica histórica de `meses=None` e lista vazia: ambas representam os doze meses.

**Resultado:** os testes e a validação de metadados foram aprovados na CI do commit `a357cec3d4d2f18d3378d881ec1e164a2008bda4`, com 255 testes aprovados nos quatro ambientes.

## Pendências de encerramento

1. **Proveniência do CSV:** o histórico do repositório e o README registram que a lista foi montada a partir da base territorial do DataSUS, mas não identificam o arquivo de origem, URL de obtenção, ato normativo, data de extração ou versão. Não há evidência suficiente para completar esses dados sem localizar a fonte original. A integridade estrutural do CSV não deve ser confundida com certificação oficial.
2. **Requisitos originais:** a redação literal dos 127 requisitos não foi recuperada. A auditoria funcional não pode ser apresentada como aprovação item a item dessa lista.
3. **Métodos de redistribuição e interpolação:** permanecem fora do escopo implementado até que sejam definidos por variável, com unidade, denominador, pesos, direção e critérios de validação.
4. **Protocolos de comparabilidade:** o motor genérico está implementado, mas cada indicador exige protocolo substantivo próprio.
5. **Validação com dados reais:** a CI testa comportamento de software. A reconciliação atual com extrações oficiais reais exige consulta reproduzível, período, parâmetros e data de obtenção.
6. **Adaptadores internacionais:** não implementar adaptadores sem arquivo público concreto, esquema, identificadores territoriais, licença e condições de uso verificáveis.

A fundação técnica pode ser considerada candidata a congelamento após a CI integralmente aprovada desta quarta revisão. Isso não equivale a certificar a proveniência do CSV, recuperar os 127 requisitos ou aprovar metodologias epidemiológicas ainda não definidas.
