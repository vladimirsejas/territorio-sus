# territorio-sus
regulação assistencial, dimensionamento e apoio à decisão no SUS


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
