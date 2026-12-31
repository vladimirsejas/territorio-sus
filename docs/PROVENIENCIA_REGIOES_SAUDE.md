# Proveniência oficial da tabela de Regiões de Saúde

## Estado: extração oficial reconciliada com complemento e nomes versionados

O arquivo distribuído em `territorio_sus/dados/regioes_saude.csv` foi reconstruído a partir do recurso oficial **Macrorregião e Região de Saúde**, publicado no Portal de Dados Abertos do SUS pelo Ministério da Saúde.

- Órgão publicador: Ministério da Saúde — Departamento de Gestão Interfederativa e Participativa (DGIP), Secretaria-Executiva.
- Conjunto: Macrorregião e Região de Saúde.
- Identificador do recurso: `3bd28e64-0a82-44d9-8de1-4894634f2b6a`.
- Página do recurso: https://dadosabertos.saude.gov.br/dataset/macrorregiao-de-saude/resource/3bd28e64-0a82-44d9-8de1-4894634f2b6a
- Download oficial: https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/dbgeral/macroregiao_de_saude_csv.zip
- A data de atualização do catálogo só é registrada quando a extração baixada mantém o mesmo hash da extração anteriormente identificada.
- Data de reconciliação registrada pelo workflow: 31/12/2026.

O arquivo ZIP contém `macroregiao_de_saude.csv`, codificado em UTF-8, delimitado por ponto e vírgula. O esquema oficial contém códigos e nomes de região, macrorregião, UF, município e população IBGE 2022.

## Evidência criptográfica

A execução automatizada do GitHub Actions obteve HTTP 200 da URL oficial e registrou:

| Artefato | SHA-256 |
|---|---|
| ZIP oficial | `7c9798df6ec2ba6401e814c59ca641bdd911230e290b7d713fa1d20207c91834` |
| CSV original dentro do ZIP | `2eceeb37114057a92a23864f13c8eb2d5f542ba0f8c9b3780be97a4dbe5ef588` |
| CSV simplificado empacotado | `285657e419fe8a22e404cbd280ca7c82c3679c022408cb0f0d78fa71b0714747` |

Os mesmos valores são gravados no manifesto versionado `territorio_sus/dados/regioes_saude.proveniencia.json`. O teste automatizado recalcula o SHA-256 do arquivo instalado e exige igualdade com o manifesto.

## Reconciliação do conteúdo

A extração oficial atual contém 5.570 códigos municipais, 27 UFs e 439 regiões. A tabela empacotada contém **5.571 municípios** porque preserva um complemento explícito da tabela territorial da branch `main`:

- `510183` — Boa Esperança do Norte (MT), região **Teles Pires - MT**. Este código não foi obtido da extração atual do Ministério da Saúde; sua origem está registrada como a tabela `main`, com o SHA do blob no manifesto.
- `530000` — não é incorporado.

Os nomes das 439 regiões são recuperados sem alteração da tabela territorial da branch `main`, por código municipal. O arquivo versionado `territorio_sus/dados/regioes_saude_nomes.json` mantém esse dicionário e registra a origem e o SHA do arquivo de referência. Assim, acentos e numerais romanos permanecem idênticos aos nomes da tabela de referência.

O CSV final contém 5.571 códigos municipais únicos, 27 UFs e 439 nomes regionais. A composição não deve ser descrita como composta exclusivamente por municípios presentes na extração atual do Ministério: há um complemento identificado e rastreável.

## Transformação aplicada

O script `scripts/sincronizar_regioes_saude_oficial.py`:

1. baixa o ZIP diretamente da URL institucional;
2. verifica o nome do arquivo interno e as colunas necessárias;
3. valida códigos municipais de seis dígitos, unicidade, 27 UFs e 439 combinações UF/região da extração;
4. usa o arquivo versionado de nomes regionais, recuperado da tabela `main`, para restaurar os rótulos exatos por código municipal;
5. acrescenta explicitamente o código 510183 quando ausente na extração oficial, registrando a origem `main` no manifesto;
6. rejeita o código 530000 e exige 5.571 municípios únicos no resultado;
7. calcula SHA-256 da fonte, do dicionário versionado e do CSV final;
8. grava o CSV e o manifesto de proveniência.

A data de atualização do catálogo não é copiada para uma nova extração quando o SHA-256 do ZIP muda. O manifesto preserva a data anterior somente quando a extração baixada tem o mesmo hash. A tabela reduzida mantém as três colunas usadas pelo pacote; campos adicionais da fonte não são incorporados.

## Vigência e interpretação

A tabela representa a extração identificada no manifesto, acrescida do complemento explicitamente documentado e com nomes regionais recuperados da referência versionada. Isso não autoriza projetar automaticamente a mesma regionalização para anos anteriores. Análises históricas devem usar a versão territorial correspondente ao período ou declarar explicitamente a limitação temporal.

## Reprodução

```bash
python scripts/sincronizar_regioes_saude_oficial.py
```

A rastreabilidade distingue a extração oficial, o complemento oriundo da branch main e o dicionário versionado de nomes; os hashes correspondentes estão registrados no manifesto. Não certifica, por si só, a adequação de uma região de saúde a uma pergunta epidemiológica específica.
