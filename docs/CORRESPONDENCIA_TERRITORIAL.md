# Correspondência territorial

## Objetivo

O módulo `territorio_sus.territorial` registra relações entre unidades territoriais de duas versões ou sistemas de codificação. Ele complementa `Territorio` e `validar_hierarquia`; não substitui esses contratos.

Uma referência territorial é identificada por país, sistema de códigos, código original e versão territorial. O código permanece como texto para preservar zeros à esquerda.

## Tipos de relação

- `EQUIVALENCIA`: correspondência um-para-um. O contrato rejeita relações um-para-muitos e muitos-para-um.
- `AGREGACAO`: uma ou mais unidades de origem relacionadas a unidades de destino agregadas.
- `DESAGREGACAO`: uma unidade de origem relacionada a múltiplas unidades de destino.
- `INTERPOLACAO`: relação que declara uma transformação espacial ou estatística mais elaborada.

Agregação, desagregação e interpolação são representadas por vínculos dirigidos. Assim, relações muitos-para-muitos podem ser registradas sem reduzir a estrutura a uma hierarquia administrativa.

## Pesos

Pesos são opcionais. Quando usados, todos os vínculos da correspondência devem ter peso finito maior ou igual a zero e a correspondência deve declarar `weight_basis`.

O contrato não exige que os pesos somem 1, pois essa regra depende da semântica e da direção da transformação. A validação de somas deverá ser implementada por método específico, quando sua interpretação estiver definida.

Um peso baseado em população não deve ser aplicado automaticamente a óbitos, internações, área ou domicílios. O campo `weight_basis` documenta a base declarada, mas não comprova sua adequação científica.

## Prova estrutural com a tabela de regiões de saúde

O exemplo executável `exemplos/correspondencia_regioes_saude.py` utiliza o arquivo `territorio_sus/dados/regioes_saude.csv` já distribuído no pacote. Ele constrói uma relação de agregação de municípios para regiões de saúde, valida os vínculos contra registros `Territorio` e verifica a ida e volta do registro JSON.

Na tabela atualmente empacotada, o teste espera 5.572 códigos municipais, 439 regiões distintas e 5.572 vínculos. Isso demonstra que os contratos conseguem representar e validar a relação de agregação em escala nacional, usando os dados que o pacote já contém.

**Limite importante:** essa prova é estrutural. O arquivo não traz, por si só, metadados suficientes para certificar a fonte documental, a vigência oficial, a versão da malha municipal ou a metodologia de regionalização. Os identificadores de sistema e versão usados no exemplo são rótulos internos da demonstração, não declarações de padrões oficiais. A prova também não redistribui indicadores nem demonstra comparabilidade epidemiológica. Antes de uso científico, a origem e a vigência da tabela devem ser confirmadas em documentação oficial.

Execute:

```bash
python exemplos/correspondencia_regioes_saude.py
```

## Proveniência e limites

Toda correspondência exige identificador, método e fonte. `evidence` pode registrar documento, publicação ou referência técnica que sustenta o mapeamento.

O contrato apenas registra a relação. Ele não:
- procura ou baixa tabelas de correspondência;
- confirma que os códigos existem em um cadastro territorial;
- redistribui indicadores, população ou eventos;
- calcula interpolação;
- declara comparabilidade epidemiológica;
- substitui avaliação da qualidade e da cobertura das fontes.

A validação cruzada dos códigos e do contexto de origem/destino contra registros `Territorio` está implementada. O próximo passo após esta prova é confirmar a fonte e a vigência da tabela e aplicar a correspondência a um indicador real, com método de agregação apropriado à variável.


## Operações numéricas disponíveis

O módulo agora oferece três operações explícitas:

- `agregar_valores`: soma valores de origem por território de destino em relações `AGREGACAO`. Cada origem pode apontar para apenas um destino. É destinada a quantidades aditivas; não deve ser usada diretamente para taxas, proporções ou médias.
- `redistribuir_valores`: aplica pesos declarados em relações `DESAGREGACAO` ou `INTERPOLACAO`. Os pesos de cada origem devem somar 1, dentro da tolerância configurada, preservando o total de cada origem.
- `aplicar_correspondencia`: seleciona a operação correspondente ao tipo de relação, incluindo transferência um-para-um em `EQUIVALENCIA`.

As funções rejeitam valores ausentes, não numéricos, booleanos e não finitos. Os resultados são retornados como dicionários de código territorial para valor numérico.

**Limite metodológico:** essas funções executam a aritmética de uma correspondência fornecida. Não estimam pesos, não escolhem denominadores, não validam se a base declarada é adequada ao indicador e não transformam automaticamente taxas em contagens. Para taxas, proporções, médias e indicadores padronizados, é necessário definir e implementar o método específico com numeradores, denominadores e protocolo científico próprios. Interpolação espacial também exige fundamentação e validação externas; o nome do tipo de relação não certifica o método.

Não foi criado adaptador internacional concreto: a interface nacional existente pode ser reutilizada, mas um adaptador de país exige fonte oficial, esquema, licença, identificadores territoriais e regras de atualização verificáveis.


## Proveniência vinculada à correspondência

A classe `ProvenienciaCorrespondencia`, em `territorio_sus.proveniencia`, liga uma correspondência territorial a uma fonte (`FonteDados`) e a uma transformação (`Transformacao`). `validar_proveniencia_correspondencia` verifica que a fonte existe, que a transformação existe, consome diretamente a fonte declarada e produz a saída identificada pelo `correspondence_id`. A evidência documental é registrada explicitamente. Essa validação garante integridade da cadeia referencial, não autenticidade externa do documento: a fonte e a evidência ainda precisam ser verificadas pelo pesquisador. A operação da transformação registrada também é usada pelo motor de comparabilidade para verificar se harmonizações requeridas foram efetivamente declaradas.
