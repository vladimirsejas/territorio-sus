# Proveniência oficial da tabela de Regiões de Saúde

## Estado: certificada por reconciliação automatizada com o recurso oficial

O arquivo distribuído em `territorio_sus/dados/regioes_saude.csv` foi reconstruído a partir do recurso oficial **Macrorregião e Região de Saúde**, publicado no Portal de Dados Abertos do SUS pelo Ministério da Saúde.

- Órgão publicador: Ministério da Saúde — Departamento de Gestão Interfederativa e Participativa (DGIP), Secretaria-Executiva.
- Conjunto: Macrorregião e Região de Saúde.
- Identificador do recurso: `3bd28e64-0a82-44d9-8de1-4894634f2b6a`.
- Página do recurso: https://dadosabertos.saude.gov.br/dataset/macrorregiao-de-saude/resource/3bd28e64-0a82-44d9-8de1-4894634f2b6a
- Download oficial: https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/dbgeral/macroregiao_de_saude_csv.zip
- Última atualização indicada no catálogo consultado: 03/12/2026.
- Data de reconciliação registrada pelo workflow: 31/12/2026.

O arquivo ZIP contém `macroregiao_de_saude.csv`, codificado em UTF-8, delimitado por ponto e vírgula. O esquema oficial contém códigos e nomes de região, macrorregião, UF, município e população IBGE 2022.

## Evidência criptográfica

A execução automatizada do GitHub Actions obteve HTTP 200 da URL oficial e registrou:

| Artefato | SHA-256 |
|---|---|
| ZIP oficial | `7c9798df6ec2ba6401e814c59ca641bdd911230e290b7d713fa1d20207c91834` |
| CSV original dentro do ZIP | `2eceeb37114057a92a23864f13c8eb2d5f542ba0f8c9b3780be97a4dbe5ef588` |
| CSV simplificado empacotado | `2a84486f40b6af79f44e69fec9b8098e5efbfdf35ece44abdbfd32a6c17812c8` |

Os mesmos valores são gravados no manifesto versionado `territorio_sus/dados/regioes_saude.proveniencia.json`. O teste automatizado recalcula o SHA-256 do arquivo instalado e exige igualdade com o manifesto.

## Reconciliação do conteúdo

A comparação direta da tabela anterior com o recurso oficial identificou:
- 5.570 códigos municipais presentes na fonte oficial;
- 27 unidades da Federação;
- 439 regiões de saúde;
- dois códigos existentes apenas no CSV antigo (`510183` e `530000`);
- diferenças de grafia/acentuação nos rótulos regionais.

O CSV antigo foi substituído por uma projeção reproduzível do recurso oficial. O arquivo atual contém exatamente 5.570 municípios, sem duplicidade, 27 UFs e 439 regiões. Os códigos são preservados como texto.

## Transformação aplicada

O script `scripts/sincronizar_regioes_saude_oficial.py`:

1. baixa o ZIP diretamente da URL institucional;
2. verifica o nome do arquivo interno e as colunas necessárias;
3. valida códigos municipais de seis dígitos, unicidade, 27 UFs e 439 combinações UF/região;
4. projeta `cod_municipio` para `municipio`, `sg_uf` para `uf` e `regiao_de_saude` mais a sigla da UF para `regiao`;
5. ordena pelo código municipal;
6. calcula SHA-256 da fonte e do resultado;
7. grava o CSV e seu manifesto de proveniência.

O workflow `testes.yml` executa essa sincronização na branch de trabalho e registra a atualização como commit. A tabela reduzida preserva a API de três colunas usada pelo pacote; campos adicionais da fonte, como macrorregião e população 2022, permanecem identificados no CSV original e no registro de proveniência, mas não são incorporados à tabela simplificada.

## Vigência e interpretação

A tabela representa a composição publicada no recurso oficial obtido em 31/12/2026, cuja atualização no catálogo era 03/12/2026. Isso não autoriza projetar automaticamente a mesma regionalização para anos anteriores. Análises históricas devem usar a versão territorial correspondente ao período ou declarar explicitamente a limitação temporal.

## Reprodução

```bash
python scripts/sincronizar_regioes_saude_oficial.py
```

A certificação refere-se à correspondência entre o arquivo empacotado e a extração identificada pelo recurso oficial e seus hashes. Não certifica, por si só, a adequação de uma região de saúde a uma pergunta epidemiológica específica.
