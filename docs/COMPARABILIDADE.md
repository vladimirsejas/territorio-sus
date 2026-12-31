# Contratos de proveniência e comparabilidade

## Estado

- Contratos de fonte e transformação: **IMPLEMENTADO**; campos obrigatórios e parâmetros JSON são validados.
- Metadados epidemiológicos estruturados: **IMPLEMENTADO**; campos textuais e códigos de país são validados.
- Motor determinístico conservador: **IMPLEMENTADO**.
- Registro serializável de resultados: **IMPLEMENTADO**.
- Cadeia ordenada de proveniência: **IMPLEMENTADO**.
- Parâmetros de transformação e resultados com estruturas JSON profundamente imutáveis: **IMPLEMENTADO**.
- Validação de hash SHA-256 opcional para saídas de transformação: **IMPLEMENTADO**.
- Adaptador hospitalar internacional: **IMPLEMENTADO PARA CHILE/DEIS**, como leitor de registros por comuna de residência; ingestão integral do ZIP oficial ainda depende de validação do esquema anual.
- Suporte integral à América Latina: **NÃO IMPLEMENTADO**.

## Regra de segurança científica

A normalização de estruturas não demonstra equivalência epidemiológica. O motor compara definições explícitas e nunca usa similaridade textual para declarar equivalência. Metadados essenciais ausentes produzem `NAO_COMPARAVEL` e não podem ser liberados por justificativa.

Diferenças de conceito, numerador, denominador, unidade, unidade de evento, período, faixa etária, cobertura, sistema ou versão de classificação são impeditivas. Diferenças em método e critérios de inclusão/exclusão, padronização etária, tipo de taxa ou versão territorial geram restrição. Método e critérios exigem `harmonizacao_metodologica`; padronização etária, tipo de taxa e versão territorial exigem, respectivamente, `padronizacao_etaria`, `harmonizacao_tipo_taxa` e `harmonizacao_territorial`. Justificativa isolada não libera essas diferenças. País diferente, isoladamente, também gera `COM_RESTRICOES`, nunca `NAO_COMPARAVEL`: a diferença exige revisão documentada das definições nacionais, fontes, cobertura e regras de produção.

O motor é uma primeira implementação conservadora. A aprovação de uma comparação exige ainda revisão substantiva do desenho epidemiológico; o status não substitui avaliação científica. Os testes cross-country usam metadados sintéticos controlados para verificar o comportamento lógico do motor. Eles **não** demonstram equivalência epidemiológica real entre países nem validam bases nacionais.

## Proveniência e resultados

A criação de um `ResultadoComparacao` exige que `periods` corresponda exatamente aos períodos dos dois metadados e que `indicator_refs` identifique os dois indicadores avaliados. A avaliação guarda essas mesmas referências. A transformação `harmonizacao_territorial` precisa consumir, direta ou indiretamente, ao menos uma fonte citada pelos indicadores. A criação também verifica se as fontes citadas pelos metadados estão registradas e se o país de cada fonte corresponde ao país do indicador. A cadeia de transformações é validada em ordem: cada entrada deve apontar para uma fonte declarada ou para a saída de uma transformação anterior. IDs de fontes duplicados, entradas desconhecidas e saídas conflitantes são rejeitados. Os parâmetros são validados como valores JSON, rejeitam NaN e infinito e são congelados recursivamente para impedir alterações posteriores. O hash de saída, quando informado, deve ser SHA-256 hexadecimal com 64 caracteres; o pacote valida o formato, mas não calcula o hash nem verifica o arquivo.

Quando a avaliação contém restrições, o padrão é bloquear. A função `exigir_comparabilidade` só aceita uma avaliação `COM_RESTRICOES` quando o chamador informa `permitir_restricoes=True` e fornece justificativa não vazia. Essa justificativa é registrada em `ResultadoComparacao.limitations` quando a comparação é criada por `criar_resultado_comparacao`. O mecanismo não autoriza `NAO_COMPARAVEL` nem metadados essenciais ausentes.

## Chile: adaptador DEIS implementado

O DEIS/MINSAL mantém dados abertos de egresos hospitalarios por comuna de residência para 2001–2023, conforme sua FAQ oficial. A página de sistemas também publica estruturas, formulários e esquemas do IEEH por ano. O acesso operacional ao sistema de registro e às bases detalhadas pode exigir credenciais; a documentação histórica descreve importação/exportação por meio de sistema autenticado.

Fontes oficiais consultadas:

- FAQ DEIS: https://deis.minsal.cl/faqs/
- Sistemas de informação DEIS: https://deis.minsal.cl/sistemas/
- Norma Técnica 235 / IEEH: https://repositoriodeis.minsal.cl/ContenidoSitioWeb2020/EstandaresNormativa/NORMA_TECNICA_235_DECRETO_EXENTO_58_SSP_2023.pdf
- Catálogo de dados abertos DEIS: https://deis.minsal.cl/inicio-prueba/

**Implementação:** `AdaptadorDEISEgresos` recebe um DataFrame já carregado; não faz download automático. O esquema do arquivo público de 2022 foi inspecionado diretamente no ZIP oficial e no dicionário que o acompanha. O CSV observado é `EGRE_DATOS_ABIERTOS_2022.csv`, com 1.597.118 registros, delimitador ponto e vírgula e codificação Windows-1252. O SHA-256 do ZIP consultado é `3a7f2d211e2985b1ef85a4ca58c7cad0a7dca48098791432872f61e6b794c450`.

Os campos efetivamente publicados incluem `COMUNA_RESIDENCIA`, `REGION_RESIDENCIA`, `ANO_EGRESO`, `GRUPO_EDAD`, `DIAG1`, `DIAG2`, `DIAS_ESTADA` e `CONDICION_EGRESO`, além de sexo, etnia, previsão e glosas territoriais. `GRUPO_EDAD` é uma faixa etária categórica, não idade em anos. O dicionário define `DIAG1` como diagnóstico principal e `DIAG2` como causa externa; por isso o contrato usa `external_cause_diagnosis`, não “diagnóstico secundário”. O dicionário escreve `DIAS_ESTAD`, enquanto o cabeçalho real do CSV usa `DIAS_ESTADA`. O arquivo de 2022 não contém coluna de mês de egreso.

A inspeção identificou o marcador literal `*` em campos tipados como ano e região. O adaptador não transforma esse marcador em ano, região ou código inventado: valores tipados indisponíveis são preservados como `None`; o marcador textual `*` também é normalizado para `None` nos campos categóricos e descritivos. Os códigos DPA observados têm cinco dígitos para comuna e dois para região. A versão pública de 2022 contém 1.557.549 registros com ano explícito 2022 e 39.569 com ano não informado.

A base pública identifica a comuna de residência, não necessariamente a comuna de atendimento. Por isso, o adaptador **não** implementa `Fluxo` e não inventa uma comuna de serviço. A unidade permanece `egreso_hospitalario`, nunca AIH. A comparação direta com AIH/SIH é bloqueada pela diferença de unidade de evento. O script `scripts/validar_deis_2022.py` foi executado no GitHub Actions (run 52922176292). A execução percorreu as 1.597.118 linhas, verificou o esquema e os domínios territoriais/temporais em todo o arquivo e adaptou 2.000 registros reais em amostra estratificada (1.000 com ano 2022 e 1.000 com ano não informado). Foram confirmados 1.557.549 registros com ano 2022, 39.569 com ano não informado e 39.569 sem região informada; os códigos de comuna estavam presentes e válidos em cinco dígitos. O teste preservou `DIAG2` como causa externa e não criou fluxos origem-destino. Essa validação cobre o arquivo de 2022, não outros anos.

## Identidade territorial

A chave contextual de um território é país + sistema de codificação + código original + versão territorial. O código é mantido como texto, preservando zeros à esquerda. O contrato não cria hierarquias, equivalências históricas ou datas administrativas que não tenham sido fornecidas pela fonte.

## Adaptadores concretos

- Brasil: `AdaptadorSIH` transforma tabelas agregadas SIH em `Fluxo`, com unidade AIH.
- Chile: `AdaptadorDEISEgresos` transforma registros DEIS em `EgresoHospitalario`, com comuna de residência e unidade egreso hospitalario.

## Interface de adaptadores

A interface mínima `AdaptadorNacional` define país, fonte, unidade do evento, sistema de códigos e o método de conversão para uma sequência de registros nacionais. `AdaptadorSIH` retorna `Fluxo`; `AdaptadorDEISEgresos` retorna `EgresoHospitalario`. A interface não força unidades ou estruturas nacionais distintas a caberem em um fluxo origem-destino artificial.
