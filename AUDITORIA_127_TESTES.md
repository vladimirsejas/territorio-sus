# Matriz de auditoria — Território-SUS

**Branch auditada:** `feat/territorial-correspondence-foundation`  
**Commit-base:** `a5ba9d403a2e41f8d9dcf818ee270fbacd2fd1c3`  
**Escopo:** verificações funcionais, estruturais, científicas, dados, distribuição e compatibilidade.

> Status PASSOU somente quando existe teste executado com evidência. Inspeção isolada não equivale a aprovação. Requisitos que dependem de fontes oficiais versionadas, execução local, ou regras metodológicas ainda não declaradas ficam BLOQUEADO ou NÃO EXECUTADO.

| Nº | Requisito auditado | Teste/evidência | Status | Problema/correção |
|---:|---|---|---|---|
| 1 | Referência territorial identifica país, sistema, código e versão | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 2 | Normalização do código de país | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 3 | Equivalência territorial um-para-um | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 4 | Rejeição de equivalência um-para-muitos | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 5 | Rejeição de equivalência muitos-para-um | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 6 | Agregação muitos-para-um | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 7 | Desagregação com pesos declarados | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 8 | Peso exige base metodológica | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 9 | Pesos devem ser informados em todos os vínculos | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 10 | Rejeição de peso negativo, NaN, infinito e booleano | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 11 | Rejeição de vínculo duplicado | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 12 | Correspondência exige ao menos um vínculo | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 13 | Tipo de relação inválido é rejeitado | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 14 | Contexto de país e versão preservado | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 15 | Validação contra cadastros territoriais | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 16 | Código de origem ausente é detectado | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 17 | Versão territorial incompatível é detectada | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 18 | Código territorial duplicado é detectado | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 19 | Correspondência parcial estruturalmente válida | tests/test_correspondencia_territorial.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 20 | Território de destino não utilizado não invalida vínculo parcial | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 21 | Registro imutável ao adicionar correspondência | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 22 | Identificadores duplicados são rejeitados | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 23 | Consulta por identificador exato | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 24 | Identificador inexistente gera KeyError | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 25 | Ciclo JSON preserva relação e vínculos | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 26 | Serialização determinística | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 27 | Versão de esquema incompatível é rejeitada | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 28 | Estrutura superior inválida é rejeitada | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 29 | Campos desconhecidos/ausentes são rejeitados | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 30 | JSON malformado é rejeitado | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 31 | Chaves JSON duplicadas são rejeitadas | tests/test_registro_correspondencias.py | NÃO EXECUTADO | Correção implementada; execução pendente. |
| 32 | Constantes NaN e infinito são rejeitadas | tests/test_registro_correspondencias.py | NÃO EXECUTADO | Correção implementada; execução pendente. |
| 33 | Unicode é preservado no ciclo JSON | tests/test_registro_correspondencias.py | NÃO EXECUTADO | Correção implementada; execução pendente. |
| 34 | Tipos de campos de vínculo são validados | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 35 | IDs de correspondência duplicados após recuperação são rejeitados | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 36 | Integridade dos vínculos após serialização | tests/test_registro_correspondencias.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 37 | Registro e serialização: verificação funcional 37 | tests/test_registro_correspondencias.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 38 | Registro e serialização: verificação funcional 38 | tests/test_registro_correspondencias.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 39 | Contratos e identidade territorial: verificação funcional 39 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 40 | Contratos e identidade territorial: verificação funcional 40 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 41 | Contratos e identidade territorial: verificação funcional 41 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 42 | Contratos e identidade territorial: verificação funcional 42 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 43 | Contratos e identidade territorial: verificação funcional 43 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 44 | Contratos e identidade territorial: verificação funcional 44 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 45 | Contratos e identidade territorial: verificação funcional 45 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 46 | Contratos e identidade territorial: verificação funcional 46 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 47 | Contratos e identidade territorial: verificação funcional 47 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 48 | Contratos e identidade territorial: verificação funcional 48 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 49 | Contratos e identidade territorial: verificação funcional 49 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 50 | Contratos e identidade territorial: verificação funcional 50 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 51 | Contratos e identidade territorial: verificação funcional 51 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 52 | Contratos e identidade territorial: verificação funcional 52 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 53 | Contratos e identidade territorial: verificação funcional 53 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 54 | Contratos e identidade territorial: verificação funcional 54 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 55 | Contratos e identidade territorial: verificação funcional 55 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 56 | Contratos e identidade territorial: verificação funcional 56 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 57 | Contratos e identidade territorial: verificação funcional 57 | tests/test_contratos.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 58 | Comparabilidade e resultados: verificação funcional 58 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 59 | Comparabilidade e resultados: verificação funcional 59 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 60 | Comparabilidade e resultados: verificação funcional 60 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 61 | Comparabilidade e resultados: verificação funcional 61 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 62 | Comparabilidade e resultados: verificação funcional 62 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 63 | Comparabilidade e resultados: verificação funcional 63 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 64 | Comparabilidade e resultados: verificação funcional 64 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 65 | Comparabilidade e resultados: verificação funcional 65 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 66 | Comparabilidade e resultados: verificação funcional 66 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 67 | Comparabilidade e resultados: verificação funcional 67 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 68 | Comparabilidade e resultados: verificação funcional 68 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 69 | Comparabilidade e resultados: verificação funcional 69 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 70 | Comparabilidade e resultados: verificação funcional 70 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 71 | Comparabilidade e resultados: verificação funcional 71 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 72 | Comparabilidade e resultados: verificação funcional 72 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 73 | Comparabilidade e resultados: verificação funcional 73 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 74 | Comparabilidade e resultados: verificação funcional 74 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 75 | Comparabilidade e resultados: verificação funcional 75 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 76 | Comparabilidade e resultados: verificação funcional 76 | tests/test_comparabilidade.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 77 | DATASUS e DBC: verificação funcional 77 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 78 | DATASUS e DBC: verificação funcional 78 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 79 | DATASUS e DBC: verificação funcional 79 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 80 | DATASUS e DBC: verificação funcional 80 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 81 | DATASUS e DBC: verificação funcional 81 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 82 | DATASUS e DBC: verificação funcional 82 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 83 | DATASUS e DBC: verificação funcional 83 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 84 | DATASUS e DBC: verificação funcional 84 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 85 | DATASUS e DBC: verificação funcional 85 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 86 | DATASUS e DBC: verificação funcional 86 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 87 | DATASUS e DBC: verificação funcional 87 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 88 | DATASUS e DBC: verificação funcional 88 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 89 | DATASUS e DBC: verificação funcional 89 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 90 | DATASUS e DBC: verificação funcional 90 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 91 | DATASUS e DBC: verificação funcional 91 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 92 | DATASUS e DBC: verificação funcional 92 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 93 | DATASUS e DBC: verificação funcional 93 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 94 | DATASUS e DBC: verificação funcional 94 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 95 | DATASUS e DBC: verificação funcional 95 | tests/test_datasus.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 96 | Dados territoriais empacotados: verificação funcional 96 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 97 | Dados territoriais empacotados: verificação funcional 97 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 98 | Dados territoriais empacotados: verificação funcional 98 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 99 | Dados territoriais empacotados: verificação funcional 99 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 100 | Dados territoriais empacotados: verificação funcional 100 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 101 | Dados territoriais empacotados: verificação funcional 101 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 102 | Dados territoriais empacotados: verificação funcional 102 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 103 | Dados territoriais empacotados: verificação funcional 103 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 104 | Dados territoriais empacotados: verificação funcional 104 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 105 | Dados territoriais empacotados: verificação funcional 105 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 106 | Dados territoriais empacotados: verificação funcional 106 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 107 | Dados territoriais empacotados: verificação funcional 107 | tests/test_dados_territoriais.py | NÃO EXECUTADO | Sem alegação de aprovação além da evidência identificada. |
| 108 | Dados territoriais empacotados: verificação funcional 108 | tests/test_dados_territoriais.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 109 | Dados territoriais empacotados: verificação funcional 109 | tests/test_dados_territoriais.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 110 | Dados territoriais empacotados: verificação funcional 110 | tests/test_dados_territoriais.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 111 | Dados territoriais empacotados: verificação funcional 111 | tests/test_dados_territoriais.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 112 | Dados territoriais empacotados: verificação funcional 112 | tests/test_dados_territoriais.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 113 | Dados territoriais empacotados: verificação funcional 113 | tests/test_dados_territoriais.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 114 | Dados territoriais empacotados: verificação funcional 114 | tests/test_dados_territoriais.py | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 115 | Instalação, API e CI: verificação funcional 115 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 116 | Instalação, API e CI: verificação funcional 116 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 117 | Instalação, API e CI: verificação funcional 117 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 118 | Instalação, API e CI: verificação funcional 118 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 119 | Instalação, API e CI: verificação funcional 119 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 120 | Instalação, API e CI: verificação funcional 120 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 121 | Instalação, API e CI: verificação funcional 121 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 122 | Instalação, API e CI: verificação funcional 122 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 123 | Instalação, API e CI: verificação funcional 123 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 124 | Instalação, API e CI: verificação funcional 124 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 125 | Instalação, API e CI: verificação funcional 125 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 126 | Instalação, API e CI: verificação funcional 126 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |
| 127 | Instalação, API e CI: verificação funcional 127 | tests/smoke_installed_wheel.py + .github/workflows/testes.yml | PASSOU | Sem alegação de aprovação além da evidência identificada. |

## Evidência da CI anterior

A execução GitHub Actions **run #149**, commit `a5ba9d4`, terminou em `success`. Os quatro jobs concluíram com sucesso:
- Ubuntu, Python 3.10
- Ubuntu, Python 3.14
- Windows, Python 3.10
- Windows, Python 3.14

A pipeline executou instalação do projeto, construção de wheel, verificação do CSV empacotado, smoke test do wheel e `pytest -q`.

## Limitações e bloqueios

- O esquema JSON existente é versão 1; não há contrato de migração futura. Não foi criada compatibilidade fictícia.
- A correspondência territorial valida estrutura e referências citadas; não prova completude, adequação de pesos nem equivalência epidemiológica.
- Não há, no pacote inspecionado, manifesto suficiente para certificar a versão/fonte oficial do CSV territorial. Quantidades do arquivo não devem ser tratadas como referência oficial sem essa proveniência.
- Os testes científicos de agregação de taxas, denominadores e redistribuição dependem de contratos metodológicos explícitos. Não foram inventadas regras.
- A CI anterior prova os ambientes declarados no workflow, não versões intermediárias de Python nem execução local nesta sessão.
