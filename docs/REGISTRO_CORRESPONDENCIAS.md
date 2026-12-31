# Registro de correspondências territoriais

## Objetivo

`RegistroCorrespondencias` organiza objetos `CorrespondenciaTerritorial`
sob identificadores únicos. O registro é imutável: adicionar uma relação
retorna uma nova instância e não altera a anterior.

## Consulta

A consulta é feita pelo identificador exato com `obter(correspondence_id)`.
`listar()` retorna os itens na ordem de inserção. IDs repetidos são rejeitados,
inclusive na construção direta do registro.

## Serialização

O formato JSON inclui `schema_version` explícita. A versão inicial é 1.
`para_json()` produz JSON determinístico, e `de_json()` reconstrói os
contratos e valida novamente os campos, os tipos de relação, os vínculos e
os pesos.

Campos ausentes ou desconhecidos e versões de esquema não suportadas são
rejeitados. Uma futura mudança incompatível deverá introduzir uma nova versão
de esquema e uma estratégia explícita de migração; o leitor não tenta adivinhar
como interpretar versões desconhecidas.

## Limites

O registro não é um catálogo oficial de correspondências e não inclui
automaticamente dados do IBGE, do DataSUS ou de outros países. Também não
valida os códigos contra cadastros `Territorio` durante a desserialização,
não calcula pesos, não redistribui indicadores e não declara comparabilidade
epidemiológica. Para validar os códigos, use explicitamente
`validar_correspondencia()` com os registros territoriais correspondentes.

O JSON é uma representação serializável para armazenamento e versionamento
pelo projeto consumidor. Esta implementação não cria banco de dados, não
faz leitura ou gravação automática em disco e não resolve conflitos entre
versões concorrentes do mesmo mapeamento.
