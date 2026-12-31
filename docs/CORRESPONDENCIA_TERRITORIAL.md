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

## Proveniência e limites

Toda correspondência exige identificador, método e fonte. `evidence` pode registrar documento, publicação ou referência técnica que sustenta o mapeamento.

O contrato apenas registra a relação. Ele não:
- procura ou baixa tabelas de correspondência;
- confirma que os códigos existem em um cadastro territorial;
- redistribui indicadores, população ou eventos;
- calcula interpolação;
- declara comparabilidade epidemiológica;
- substitui avaliação da qualidade e da cobertura das fontes.

A validação cruzada dos códigos e do contexto de origem/destino contra registros `Territorio` já está implementada. A próxima etapa será construir um registro versionado de correspondências, com carregamento e consulta reproduzíveis, mantendo a correspondência territorial separada da avaliação epidemiológica.
