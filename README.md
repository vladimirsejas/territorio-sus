# territorio-sus

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25176788.svg)](https://doi.org/10.5281/zenodo.25176788)

**Sua região de saúde consegue atender quem mora nela?**

O territorio-sus responde essa pergunta para qualquer região do Brasil, com os
dados públicos de internações do SUS. Você digita uma linha, e o programa baixa
os dados, faz a conta e entrega uma planilha do Excel. Não precisa saber
programar.

## O que é uma região de saúde

No SUS, os municípios são agrupados em **regiões de saúde**. A ideia é que os
vizinhos organizem juntos a rede de atendimento: nem toda cidade precisa ter
todos os serviços, mas a região deveria resolver boa parte do que a população
precisa.

O programa mede o quanto isso acontece nas internações.

## O que ele mostra

Para cada região:

| Pergunta | Nome usado na área |
|---|---|
| Quantos moradores se internaram na própria região? | atendimento na região |
| Quantos precisaram se internar fora dela? | evasão |
| Para onde eles foram? | destino |
| Quanto do que a região atende vem de fora? | invasão |

## Um exemplo real: região de Rio Claro (SP), 2025

| Indicador | Valor |
|---|---:|
| Internações de moradores | 13.513 |
| Atendidas na própria região | 9.971 (73,8%) |
| Atendidas fora | 3.542 (26,2%) |
| Principal destino de quem saiu | Piracicaba, 2.816 (79,5% das saídas) |
| Atendimentos a moradores de fora | 2.001 (16,7% do que a região atende) |

Em outras palavras: de cada 100 internações de moradores, cerca de 26 foram
feitas fora da região. No Brasil, em 2025, 84,5% das internações foram feitas
na própria região (439 regiões).

## Para a ficha da região: leitos, internações e câncer

```
py -m territorio_sus hospitais SP 2024
```

Grava `hospitais_SP_2024.csv`, com o ano e a fonte de cada linha, que a ficha do [Mosaico SUS](https://github.com/vladimirsejas/mosaico-sus)
lê com `--dados-hospitais`. Ele responde, para cada região:

| Pergunta | Fonte |
|---|---|
| Quantos leitos existem, quantos são do SUS e quantos de UTI? | CNES, dezembro do ano |
| Quem sai da região vai aonde? Havia leito SUS desse tipo aqui? | SIH |
| Por grupo de doença: quanto tempo ficam, quantos usam UTI, quantos morrem internados? | SIH |
| Onde os moradores fazem quimioterapia e radioterapia? | SIA (APAC) |

É só descrição. Sair da região mesmo havendo leito pode ter muitas razões, casos graves são
transferidos, e não há ranking de hospitais. Contam só os hospitais do próprio estado; leito
cadastrado pode não estar em uso; contagens de 1 a 4 não são mostradas. São Paulo baixa algumas
centenas de megabytes (nada fica guardado).

## Consultar capacidades implementadas

O registro de capacidades informa quais operações estão efetivamente disponíveis
no pacote. Ele não apresenta países planejados como se já fossem suportados.

```
py -m territorio_sus capacidades
py -m territorio_sus capacidades --pais BR
```

A primeira fundação de contratos comuns também está disponível para uso em
Python: `Territorio`, `Fluxo`, `Indicador` e
`AvaliacaoComparabilidade`. Esses contratos preservam identificadores
territoriais como texto e registram país, período, unidade do evento e
proveniência. O adaptador Chile/DEIS já lê registros de egresos hospitalarios
por comuna de residência. O arquivo oficial de 2022 foi validado em CI: 1.597.118
linhas percorridas e 2.000 registros reais adaptados em amostra estratificada.
Isso não significa cobertura integral da América Latina nem validação dos demais anos.

A função `adaptar_fluxos_sih` converte tabelas agregadas do SIH/SUS para o
contrato comum de fluxo. A unidade registrada é AIH; portanto, não se deve
interpretar a contagem como pessoas únicas. A interface `AdaptadorNacional`
define o contrato mínimo para adaptadores de diferentes países, e
`AdaptadorSIH` implementa esse contrato sem substituir a função histórica. O `AdaptadorDEISEgresos` implementa a leitura dos egresos hospitalarios do Chile por comuna de residência, retornando registros `EgresoHospitalario` sem inventar município de atendimento.

Os contratos `FonteDados` e `Transformacao` registram proveniência;
`MetadadosIndicador` descreve definições epidemiológicas; e
`avaliar_comparabilidade` aplica regras explícitas e conservadoras.
`ResultadoComparacao` permite serializar a trilha de auditoria.
`criar_resultado_comparacao` conecta avaliação, fontes e transformações,
validando se as fontes citadas pelos indicadores foram registradas. Diferenças
de país exigem revisão e autorização explícita com justificativa; diferenças
essenciais continuam bloqueadas. Consulte
[`docs/COMPARABILIDADE.md`](docs/COMPARABILIDADE.md) para estados, limites e
estado da implementação chilena. O adaptador do DEIS já está disponível para registros por comuna de residência; ele não produz fluxos origem-destino porque a fonte pública não informa necessariamente a comuna de atendimento.

### Registrar uma transformação reproduzível

Os contratos de proveniência podem ser usados sem executar uma análise internacional. Registre a fonte, os parâmetros da transformação e, quando disponível, o SHA-256 do arquivo produzido:

```python
from territorio_sus import FonteDados, Transformacao, para_json

fonte = FonteDados(
    source_id="sih-2025",
    country_code="BR",
    institution="Ministério da Saúde",
    dataset="SIH/SUS",
    period="2025",
    retrieval_date="2026-12-31",
)

transformacao = Transformacao(
    transformation_id="agregacao-municipal-2025",
    input_source_ids=("sih-2025",),
    operation="aggregate",
    parameters={"group_by": ["MUNIC_RES", "MUNIC_MOV"], "year": 2025},
    output_id="fluxos-sih-2025",
    software_version="0.3.0",
)

print(para_json(transformacao))
```

Os parâmetros são congelados depois da criação do objeto e validados para serialização JSON. Se o hash de saída for informado, deve ser SHA-256 hexadecimal. O contrato registra o hash, mas não calcula nem verifica o arquivo por conta própria. Veja os limites e regras em [Contratos de proveniência e comparabilidade](docs/COMPARABILIDADE.md).

## Como instalar (Windows)

1. Instale o [Python](https://www.python.org/downloads/) 3.10 ou mais novo. Na
   instalação, marque a opção **Add python.exe to PATH**, se ela aparecer.
2. Abra o **PowerShell** (menu Iniciar, digite `powershell`).
3. Cole a linha abaixo e aperte Enter:

```
py -m pip install https://github.com/vladimirsejas/territorio-sus/archive/refs/heads/main.zip
```

No Linux ou no Mac, troque `py` por `python3` em todos os comandos.

## Como usar

Primeiro, crie uma pasta para os resultados e entre nela (uma linha de cada
vez):

```
mkdir C:\territorio-sus
cd C:\territorio-sus
```

Depois, informe o estado e o ano:

```
py -m territorio_sus baixar SP 2025
```

Ou o país inteiro:

```
py -m territorio_sus baixar BR 2025
```

Quando aparecer `Planilha gravada`, o arquivo `resultado_SP_2025.xlsx` (ou
`resultado_BR_2025.xlsx`) está na pasta. É só abrir no Excel ou em outro
programa de planilhas.

**Quanto demora?** Depende da sua internet e do computador. Como referência, em
um computador pessoal, São Paulo levou poucos minutos e o Brasil inteiro, menos
de uma hora. São Paulo é o estado com os maiores arquivos.

**Quer só testar?** Este comando baixa um mês de um estado pequeno:

```
py -m territorio_sus baixar AC 2025 --meses 1
```

**A internet caiu durante o Brasil inteiro?** Rode a mesma linha, na mesma
pasta. O programa valida o arquivo parcial e continua a partir dos estados
concluídos. Se o checkpoint estiver corrompido ou inconsistente, ele interrompe
a retomada em vez de pular estados silenciosamente.

## Equador (dados do INEC)

O mesmo cálculo de evasão e invasão funciona com as internações (egresos) do Equador.

1. Abra https://www.ecuadorencifras.gob.ec/camas-y-egresos-hospitalarios/ e baixe o arquivo "datos abiertos" do ano que quiser. Não precisa extrair o ZIP.
2. No terminal, informe o arquivo:

```
python -m territorio_sus equador datos_abiertos_ECEH_2025.zip
```

Opções: `--nivel canton` (o padrão é `provincia`), `--ano 2025` (ou vários arquivos e uma faixa, como `--ano 2022-2025`), `--doenca I21` e `--csv`.

Moradores no exterior (código 88) e residências fora da tabela oficial são contados à parte. O esquema foi conferido no arquivo de 2025; outros anos precisam ter as colunas `cant_res`, `cant_ubi` e `anio_egr`. Os dados do INEC são publicados sob licença CC-BY-4.0.

## México (SAEH, Secretaría de Salud)

O cálculo compara a **entidade de residência habitual** do paciente com a entidade federativa do hospital. A residência vem de `entidad`; a localização do hospital é obtida ligando `clues` ao catálogo CLUES da DGIS. A unidade contada é o egreso hospitalario (episódio), não uma pessoa única.

1. Baixe a base SAEH compilada pelo INSP em https://riisp.insp.mx/nada/index.php/catalog/18 (arquivo ZIP; não precisa extrair).
2. Baixe o catálogo oficial CLUES na [página da DGIS](https://www.dgis.salud.gob.mx/contenidos/intercambio/clues_gobmx.html). A página disponibiliza o arquivo **Establecimientos de Salud (XLSX)**; o [arquivo de setembro de 2026](https://gobi.salud.gob.mx/gobi/catalogos/catalogosmaestros/ESTABLECIMIENTO_SALUD_202609.xlsx?V=2026.10.27) é o download direto consultado nesta revisão. Prefira sempre o link da página da DGIS para obter a edição mais recente. Exporte/Salve como CSV e disponibilize as colunas `clues`, `clave_entidad` e `nombre_entidad` com esses nomes. O catálogo é aberto a todo o setor saúde e a DGIS informa que não há restrições para uso das variáveis CLUES.
3. Execute:

```
python -m territorio_sus mexico Base_Saeh_Egresos_2008_2024.zip --catalogo catalogo_clues.csv --ano 2024
```

`--ano` aceita um ano, vários ou uma faixa; sem ele, usa todos os anos presentes no arquivo. O código não impõe limite de anos. `--doenca I21` filtra `afecprin`, definida pelo INSP como **código CIE-10 da reseleção da afección principal** (não confundir com diagnóstico inicial); `--csv` também grava as tabelas em CSV.

### Significado das variáveis SAEH

- `entidad`: entidade de residência habitual do paciente, não a entidade do hospital.
- `clues`: Clave Única de Establecimientos en Salud, identificador do estabelecimento de saúde; o catálogo DGIS permite recuperar sua entidade.
- `afecprin`: código CIE-10 da reseleção da afección principal.
- `anio_base`: ano da base de dados. O dicionário da tabela Egresos documenta valores de 2008 a 2024. É o ano-base informado pela fonte, não uma variável de data de atendimento independente.

A variável `entidad` documenta estas categorias especiais além dos estados (01–32): `37` Estados Unidos de América; `38` Resto de América Latina; `39` Otro continente; `77` Se ignora; `88` No aplica; `99` No especificado. O programa preserva e apresenta as contagens de cada categoria separadamente, sem convertê-las em estados mexicanos. Todas ficam fora dos percentuais estaduais.

A base corresponde à Secretaría de Salud. Não representa todo o sistema hospitalar mexicano: IMSS, ISSSTE e rede privada não estão incluídos. Hospitais cuja CLUES não encontre correspondência estadual válida no catálogo também ficam fora dos percentuais e são contabilizados separadamente.

### Condições de uso e citação do INSP

O RIISP informa que o acesso aos microdados é gratuito e direto. Autoriza o uso desde que a fonte seja citada, para permitir que terceiros verifiquem a informação. O INSP declara que não se responsabiliza pela interpretação ou aplicação dos resultados. A página registra **“Derechos reservados INSP-UISP 2022”**; ela não apresenta uma licença aberta do tipo CC-BY para esta base, portanto o projeto não a rotula como CC-BY nem presume direitos além das condições expressas pelo RIISP.

A página do estudo fornece a seguinte forma de citação (reproduzida conforme publicada, inclusive o intervalo 2008–2020 no título da referência):

> Fuente: Palacio-Mejía Lina Sofía, Hernández-Ávila Juan Eugenio, Morales-Carmona Evangelina, Espín-Arellano Lucino Iván, Molina-Vélez Diana. Egresos hospitalarios Secretaría de Salud/DGIS 2008-2020. Base de datos estandarizada. Unidad de Inteligencia en Salud Pública. Instituto Nacional de Salud Pública. Elaborado con el Proyecto 1303 Sistema para el análisis espacio-temporal y visualización cuantitativa de la situación general de los principales problemas de salud, los recursos y costos, a partir de la vinculación de grandes bases de datos del sector salud en México. Financiado por PRONACE - CONACYT. 2022. Cuernavaca, Morelos, México. Disponible en: https://riisp.insp.mx

A citação é a exigida pela página atual do estudo; como o título da referência mantém 2008–2020 enquanto o catálogo descreve a série SAEH 2008–2024, preserve o texto oficial e identifique no trabalho a versão/período efetivamente utilizado.

## Só uma doença, vários anos, CSV

```
py -m territorio_sus baixar AC 2022-2024 --doenca I60-I69 --csv
```

- `--doenca` escolhe internações pelo **diagnóstico principal**, em CID-10. Vale
  um código (`I21`, que inclui `I219`), uma faixa (`I60-I69`) ou vários
  (`C50 C53`). Diagnósticos secundários não entram.
- Os anos podem ser uma faixa (`2022-2024`) ou uma lista (`2022 2024`). O
  resultado é a soma dos anos.
- `--csv` grava, além da planilha, um CSV das regiões e outro dos destinos
  (números sem arredondamento).

Com um filtro, as regiões podem ficar com poucas internações; leia a aba
**Avisos**.

## Como ler a planilha

Ela tem quatro abas.

**Regiões** (uma linha por região)

| Coluna | O que quer dizer |
|---|---|
| Internações de moradores | de quem mora na região, onde quer que tenha sido atendido |
| Atendidas na própria região | moradores internados na própria região |
| Atendidas fora | moradores internados em outra região |
| % na própria região | quanto maior, mais a região resolve para os seus |
| % fora (evasão) | a parte que precisou sair |
| Atendimentos feitos na região | tudo o que os hospitais dali internaram |
| De moradores de fora | pacientes que vieram de outras regiões |
| % de fora (invasão) | quanto do atendimento da região é para quem vem de fora |

**Para onde vão**: para cada região, as regiões que receberam os moradores que
saíram, da maior para a menor.

**Contagem**: quantas internações foram lidas, usadas e deixadas de fora, para
você conferir.

**Avisos**: problemas que mudam a leitura dos números. Leia antes de usar.

## Usar os seus próprios dados

Se você já tem uma tabela de internações, use dois arquivos (CSV ou Parquet):

- as internações, com as colunas `MUNIC_RES` (município onde a pessoa mora) e
  `MUNIC_MOV` (município onde foi internada), em código do IBGE;
- as regiões, com as colunas `municipio` e `regiao`.

```
py -m territorio_sus internacoes.csv regioes.csv
```

Há um exemplo pronto, com dados inventados, na pasta [`exemplos`](exemplos).

Para testar **outra divisão de regiões** nos dados do DataSUS:

```
py -m territorio_sus baixar SP 2025 --regioes minhas_regioes.csv
```

## Cuidados na interpretação

- O programa conta **internações, não pessoas**. Quem se interna duas vezes
  conta duas vezes. Internações muito longas geram novas AIH (o registro de
  internação do SUS) de continuação, que também são contadas.
- Os dados **não mostram fila de espera** nem quem ficou sem atendimento.
- **Sair da região não quer dizer que o atendimento falhou.** Alguns serviços
  de alta complexidade são concentrados de propósito.
- Rodando **um estado só**, quem se internou em outro estado não aparece. Para
  contar essas pessoas, use `BR`.
- O ano é o de **processamento** no DataSUS. Internações do fim do ano podem
  estar nos arquivos do ano seguinte.
- A tabela territorial empacotada contém 5.571 municípios, 27 UFs e 439 regiões.
  A extração oficial do Ministério da Saúde fornece 5.570 municípios; Boa
  Esperança do Norte (510183, MT) é mantido como complemento explícito da tabela
  versionada da branch main. Os nomes regionais também são recuperados dessa
  tabela versionada para preservar acentos e grafia. O código 530000 não é
  incluído. Consulte [a auditoria de proveniência](docs/PROVENIENCIA_REGIOES_SAUDE.md).

## Os números conferem?

Os totais de 2025 foram comparados em 14/12/2026 com o TabNet do Ministério da
Saúde (Procedimentos hospitalares do SUS, por local de internação, Brasil,
processamento de janeiro a dezembro de 2025).

| Medida | territorio-sus | TabNet |
|---|---:|---:|
| Brasil, AIH aprovadas | 14.648.815 | 14.648.815 |
| São Paulo, AIH aprovadas | 2.950.445 | 2.950.445 |

Os totais das 27 unidades da federação são iguais, um a um. A conferência é dos
totais; o TabNet não traz pronto o percentual atendido na própria região.

O número a comparar é a coluna **AIH aprovadas**. A coluna **Internações** do
TabNet é menor (14.513.602 em 2025). O Ministério ainda pode atualizar os dados
recentes, então um novo download pode dar outros valores.

## De onde vêm os dados

Do SIH/SUS (Sistema de Informações Hospitalares), nos arquivos públicos do
DataSUS. Eles não trazem o nome de ninguém, e o programa guarda só a contagem
de internações por município de moradia e de atendimento.

## Uso em Python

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

## Correspondência territorial (contrato inicial)

O pacote também oferece contratos Python para registrar correspondências entre
versões territoriais: equivalência um-para-um, agregação, desagregação e
interpolação. As relações podem ser validadas contra registros `Territorio`
de origem e destino. O contrato registra método, fonte e base dos pesos, mas
não redistribui dados nem declara comparabilidade epidemiológica.

Consulte [CORRESPONDENCIA_TERRITORIAL.md](docs/CORRESPONDENCIA_TERRITORIAL.md)
para conhecer os limites e as regras desse recurso.

## Como ajudar

Encontrou um erro ou tem uma ideia? Abra uma
[issue](https://github.com/vladimirsejas/territorio-sus/issues). Veja
[CONTRIBUTING.md](CONTRIBUTING.md). As mudanças de cada versão estão no
[CHANGELOG.md](CHANGELOG.md).

## Como citar

Queiroz Sejas, V. (2026). *territorio-sus: atendimento, evasão e invasão nas
regiões de saúde do SUS* (versão 0.3.0). Zenodo.
https://doi.org/10.5281/zenodo.25176788

## Autor

Vladimir Queiroz Sejas, estudante de Inteligência Artificial na Fatec Rio Claro
Prof. Álvares Gracioli.

Licença [MIT](LICENSE): pode usar, copiar e modificar, mantendo o aviso de
autoria.

## Cobertura latino-americana

O projeto mantém a distinção entre município de residência e município de internação no SIH/SUS. A pesquisa de fontes oficiais para ampliar essa análise aos demais países está documentada em [Cobertura latino-americana](docs/COBERTURA_LATINOAMERICANA.md), incluindo países não elegíveis e as validações do Equador e do México. Não trate dados agregados por hospital ou por residência como matriz origem–destino.
