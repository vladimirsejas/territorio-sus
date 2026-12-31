# Inspeção da arquitetura e lacunas — Território-SUS

**Branch:** `feat/territorial-correspondence-foundation`  
**Commit validado:** `eab137fdd154045c403bfeafe329c1a7ecaa52db` (run 274)  
**Inspeção:** 31/12/2026

## Resultado da inspeção

A arquitetura já contém os módulos centrais de análise SIH/SUS, contratos territoriais, adaptadores, proveniência, metadados epidemiológicos, comparabilidade e resultados auditáveis. Não foi identificada justificativa para criar módulos paralelos com as mesmas responsabilidades.

A CI do commit `eab137fdd154045c403bfeafe329c1a7ecaa52db` concluiu com **297 testes aprovados em cada uma das quatro combinações**: Ubuntu/Python 3.10, Ubuntu/Python 3.14, Windows/Python 3.10 e Windows/Python 3.14. A pipeline também validou instalação, wheel, inclusão do CSV e manifesto territorial, smoke test do wheel e auditoria da fonte oficial.

## Inventário funcional

| Área | Implementação existente | Estado observado | Lacuna real |
|---|---|---|---|
| Análise de fluxos SIH | `regioes.py`, `datasus.py`, `dbc.py` | Implementada; testes existentes | Testes sintéticos não substituem reconciliação atual com fonte oficial e downloads reais controlados. |
| Filtro CID-10 | `cid.py` | Implementado; testes existentes | Validar a cobertura de casos limítrofes da tabela SIGTAP/CID usada pelo projeto, sem ampliar o escopo. |
| Resumo hospitalar | `hospitais.py` | Implementado; testes existentes | Fontes e limitações operacionais precisam continuar explícitas; leito cadastrado não equivale a disponibilidade. |
| Contratos territoriais | `contratos.py` | Implementados; testes existentes | A hierarquia valida os registros fornecidos, mas não importa nem certifica cadastros oficiais. |
| Adaptadores nacionais | `adaptadores.py` | Brasil: SIH; Chile: DEIS egresos por comuna de residência, ambos com testes | O adaptador DEIS não representa fluxos origem-destino; outros países ainda dependem de fonte e esquema confirmados. |
| Proveniência | `proveniencia.py` | Fontes, transformações e vínculo fonte→transformação→correspondência implementados e testados | A autenticidade documental e a conferência de hashes contra arquivos externos ainda dependem de evidência/artefato disponível. |
| Metadados epidemiológicos | `metadados.py` | Implementados; testes existentes | A completude dos campos não prova validade científica das definições preenchidas. |
| Comparabilidade | `comparabilidade.py` | Motor determinístico, códigos de motivo e bloqueio por transformação exigida implementados e testados | Equivalência científica final ainda exige protocolo por indicador e revisão substantiva; justificativa isolada não substitui harmonização territorial/nacional ou padronização etária. |
| Resultados auditáveis | `resultados.py` | Implementados; testes existentes | Não substituem auditoria externa da fonte ou do método. |
| Correspondência territorial | `territorial/correspondencia.py` e `territorial/registro.py` | Contratos, validação estrutural e serialização implementados; testes ampliados | Não redistribui valores nem calcula interpolação. Não implementar sem definir semântica e método de cada variável. |
| CSV de regiões | `dados/regioes_saude.csv` e manifesto JSON | Reconstruído do recurso oficial do MS; SHA-256 e reconciliação automatizados; 5.570 municípios, 27 UFs e 439 regiões | A versão observada tem atualização de catálogo em 03/12/2026; séries históricas precisam de versão temporal própria. |

## Implementação numérica nesta revisão

A lacuna de execução numérica foi parcialmente fechada sem criar módulo paralelo. O módulo existente `territorio_sus/territorial/correspondencia.py` agora contém `agregar_valores`, `redistribuir_valores` e `aplicar_correspondencia`. Agregação soma quantidades aditivas; desagregação/interpolação aplicam pesos explícitos por origem cuja soma deve ser 1, preservando totais. A API pública exporta as três funções. Testes específicos cobrem sucesso, entradas ausentes/inválidas, pesos não normalizados e acumulação em destinos.

A implementação é um mecanismo matemático conservador, não um método científico universal: não estima pesos e não trata taxas, proporções ou médias sem numeradores/denominadores. O adaptador chileno DEIS foi implementado para egresos por comuna de residência, sem inventar comuna de atendimento. Outros países continuam pendentes de fonte e esquema confirmados.

## Proveniência territorial e validação de comparabilidade

Foi acrescentado `ProvenienciaCorrespondencia`, que vincula `correspondence_id`, `source_id`, `transformation_id` e evidência. `validar_proveniencia_correspondencia` verifica existência e unicidade das referências, ordem da cadeia, consumo da fonte declarada e correspondência entre a saída da transformação e o identificador da correspondência. A verificação é referencial: não atesta autenticidade externa da fonte.

O motor de comparabilidade agora explicita transformações obrigatórias para diferenças de versão territorial (`harmonizacao_territorial`), país (`revisao_contexto_nacional`), padronização etária (`padronizacao_etaria`) e tipo de taxa (`harmonizacao_tipo_taxa`). `exigir_comparabilidade` não autoriza essas restrições apenas com justificativa: a transformação correspondente precisa constar entre as operações aplicadas. `criar_resultado_comparacao` deriva as operações aplicadas das transformações rastreadas. Diferenças essenciais de conceito, numerador, denominador, unidade, período, faixa etária e cobertura continuam bloqueando a comparação.

## O que foi preservado

- API pública histórica de análise de regiões, SIH, CID e resumo hospitalar.
- Contratos comuns `Territorio`, `Fluxo`, `Indicador` e avaliação de comparabilidade.
- Interface `AdaptadorNacional` e adaptador concreto `AdaptadorSIH`.
- Contratos de fonte, transformação, metadados e resultado de comparação.
- Estrutura de correspondência territorial e registro JSON versionado.

## Correções e testes acrescentados nesta branch

- Leitura JSON estrita: rejeita chaves duplicadas e constantes NaN/Infinity.
- Validações de correspondência territorial: identidade contextual, tipos de relação, pesos, duplicidade, referências e incompatibilidade de contexto.
- Integridade estrutural do CSV distribuído, sem confundir integridade com proveniência oficial.
- Testes de falhas de download SIH: retry transitório, arquivo remoto ausente, esgotamento de tentativas, parâmetros inválidos e falha de gravação.
- Validação de ano e meses antes de qualquer operação de rede ou leitura do parcial nacional.
- Validação estrutural e semântica do checkpoint nacional antes de retomar downloads: esquema, UFs, identificadores territoriais, contagens inteiras finitas e ausência de chaves territoriais duplicadas.
- Validação dos metadados epidemiológicos: tipos textuais, valores vazios, códigos de país e normalização.
- Testes de hierarquia territorial e cadeia de proveniência, incluindo IDs duplicados e referências futuras.

## Pendências que não devem ser resolvidas por suposição

1. **Vigência histórica da regionalização:** a origem e o conteúdo da extração atual estão certificados pelo recurso oficial e manifesto SHA-256; séries históricas exigem versões históricas correspondentes.
2. **Redistribuição e interpolação:** definir por variável a direção, unidade, denominador, base dos pesos, tratamento de totais e critérios de validação. Não existe regra universal segura para aplicar a qualquer indicador.
3. **Comparabilidade epidemiológica:** aprovar protocolos por indicador, incluindo numerador, denominador, população, período, unidade do evento, classificação e padronização.
4. **Outros adaptadores internacionais:** Chile DEIS está implementado para egresos por comuna de residência; ampliar países exige a mesma validação de fonte, esquema, identificadores territoriais, licença e semântica do evento.
5. **Validação com dados reais:** DEIS 2022 foi validado contra o ZIP oficial: 1.597.118 linhas percorridas e 2.000 registros reais adaptados em amostra estratificada. A reconciliação do SIH com TabNet e a validação de outros anos/países continuam separadas.

## Limite desta auditoria

A lista canônica original com a redação dos 127 requisitos não está disponível no material recuperado desta sessão. O arquivo anterior continha descrições reconstruídas, que não podem ser apresentadas como transcrição fiel dos requisitos originais. Por isso, esta inspeção classifica as capacidades e lacunas verificáveis do repositório, mas não atribui aprovação individual aos 127 itens sem a lista-fonte.

## Evidência de CI e verificação de duplicações

A CI do commit `eab137fdd154045c403bfeafe329c1a7ecaa52db` concluiu com sucesso nos quatro ambientes: Ubuntu/Python 3.10, Ubuntu/Python 3.14, Windows/Python 3.10 e Windows/Python 3.14. Cada ambiente instalou o pacote, construiu o wheel, verificou a inclusão de `dados/regioes_saude.csv` e do manifesto, executou o smoke test do wheel e concluiu `python -m pytest -q` com **297 testes aprovados**.

Execução: https://github.com/vladimirsejas/territorio-sus/actions/runs/52922176292

A varredura anterior dos 18 arquivos Python encontrou 180 funções e nenhum nome duplicado. Nesta revisão foram adicionadas cinco funções DEIS para cenários novos, totalizando 185 funções; a suíte executa 297 casos por causa de parametrizações. A verificação de nomes não prova ausência absoluta de redundância semântica, mas os cinco novos cenários cobrem comportamentos antes não testados.

## Limites ainda abertos

- A proveniência da extração territorial atual está certificada; a vigência histórica requer versões específicas. Ver `docs/PROVENIENCIA_REGIOES_SAUDE.md`.
- A redação original dos 127 requisitos não foi recuperada, portanto não há aprovação individual desses itens.
- Redistribuição e interpolação numérica dependem de método definido por variável.
- Comparabilidade exige protocolos científicos específicos por indicador.
- Reconciliação com extrações oficiais reais é uma validação de dados separada da CI.
- O checkpoint nacional agora é validado antes de ser usado para pular UFs. Arquivos com colunas inesperadas, UF desconhecida, identificação territorial vazia, contagens inválidas ou linhas duplicadas são rejeitados; não são tratados como estados concluídos.
- O adaptador Chile/DEIS está implementado para registros por comuna de residência; demais países seguem condicionados à validação das fontes e dos esquemas.

A CI aprovada demonstra que os testes e verificações automatizadas passam nos quatro ambientes. Não certifica a origem da tabela, não substitui validação epidemiológica e não resolve as pendências metodológicas.
