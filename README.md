# territorio-sus

Regulação assistencial, dimensionamento e apoio à decisão no SUS.

**Sua região atende quem mora nela? Descubra com dois arquivos.**

## Uso rápido

Precisa do Python 3.10 ou mais novo. Na pasta do projeto, instale uma vez:

```
python -m pip install .
```

Depois rode o exemplo:

```
python -m territorio_sus exemplos/internacoes.csv exemplos/regioes.csv
```

Sai o arquivo `resultado.xlsx`, com as regiões, o destino de quem saiu, a
contagem do que foi usado e os avisos. O primeiro arquivo precisa das colunas
`MUNIC_RES` e `MUNIC_MOV`; o segundo, de `municipio` e `regiao`. Os dados do
exemplo são inventados.

## Baixar os dados do DataSUS

Você não precisa procurar arquivo nenhum. Informe o estado e o ano:

```
python -m territorio_sus baixar SP 2025
```

Ou o país inteiro:

```
python -m territorio_sus baixar BR 2025
```

O programa baixa os arquivos de cada mês, soma as internações por município de
moradia e de atendimento, grava um `internacoes_*.csv` e a planilha
`resultado_*.xlsx`. A lista das regiões de saúde já vem no pacote. Para usar
outra divisão, passe `--regioes meu_arquivo.csv`. Para um teste curto, use um
mês de um estado pequeno: `python -m territorio_sus baixar AC 2025 --meses 1`.

- **Um estado só:** quem se interna em outro estado não aparece.
- **BR:** são 324 arquivos por ano e demora muito. Se a internet cair, rode o
  mesmo comando na mesma pasta: ele continua a partir do último estado
  concluído.
- É preciso internet com acesso ao FTP do DataSUS. O pacote opcional
  `datasus-dbc` deixa a leitura mais rápida.

A lista de regiões (5.572 municípios, 439 regiões) foi montada a partir da base
territorial do DataSUS. As regiões mudam com o tempo; confira se ela vale para o
ano analisado.

## O que já faz

Você entrega as internações do SUS e um mapa de regiões de saúde. O programa
mostra, para cada região:

- quantos moradores foram internados dentro da própria região;
- quantos precisaram sair dela (evasão);
- quantos atendimentos da região são de moradores de fora (invasão).

```python
import pandas as pd
from territorio_sus import avaliar_regioes

internacoes = pd.DataFrame(
    {"MUNIC_RES": ["350010", "350010"], "MUNIC_MOV": ["350010", "350030"]}
)
mapa = pd.DataFrame({"municipio": ["350010", "350030"], "regiao": ["A", "B"]})

resultado = avaliar_regioes(internacoes, mapa)
print(resultado.regioes)
print(resultado.resumo)
print(resultado.avisos)
```

## Limites dos dados

- O SIH conta internações aprovadas (AIH), não pessoas. Quem se interna duas
  vezes conta duas vezes.
- Internações muito longas geram novas AIH de continuação (`IDENT` igual a
  5), que também são contadas.
- O SIH não mostra fila de espera nem quem ficou sem atendimento.
- Se a tabela tiver só os hospitais de um estado, quem se internou em outro
  estado não aparece.
- Sair da região não quer dizer, sozinho, que o atendimento falhou. Alguns
  serviços de alta complexidade são concentrados de propósito.

## Testes

```
python -m pytest
```

## Como ajudar

Veja [CONTRIBUTING.md](CONTRIBUTING.md). As mudanças de cada versão estão no
[CHANGELOG.md](CHANGELOG.md). Licença [MIT](LICENSE).
