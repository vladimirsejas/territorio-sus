# Contratos de proveniência e comparabilidade

## Estado

- Contratos de fonte e transformação: **IMPLEMENTADO**; campos obrigatórios e parâmetros JSON são validados.
- Metadados epidemiológicos estruturados: **IMPLEMENTADO**; campos textuais e códigos de país são validados.
- Motor determinístico conservador: **IMPLEMENTADO**.
- Registro serializável de resultados: **IMPLEMENTADO**.
- Cadeia ordenada de proveniência: **IMPLEMENTADO**.\n- Parâmetros de transformação e resultados com estruturas JSON profundamente imutáveis: **IMPLEMENTADO**.\n- Validação de hash SHA-256 opcional para saídas de transformação: **IMPLEMENTADO**.
- Adaptador hospitalar internacional: **NÃO IMPLEMENTADO**.
- Suporte integral à América Latina: **NÃO IMPLEMENTADO**.

## Regra de segurança científica

A normalização de estruturas não demonstra equivalência epidemiológica. O motor compara definições explícitas e nunca usa similaridade textual para declarar equivalência. Metadados essenciais ausentes produzem `NAO_COMPARAVEL` e não podem ser liberados por justificativa.

Diferenças de conceito, numerador, denominador, unidade, unidade de evento, período, faixa etária, cobertura, sistema ou versão de classificação são impeditivas. Diferenças em método, critérios de inclusão/exclusão, padronização etária, tipo de taxa ou versão territorial geram restrição para revisão. País diferente, isoladamente, também gera `COM_RESTRICOES`, nunca `NAO_COMPARAVEL`: a diferença exige revisão documentada das definições nacionais, fontes, cobertura e regras de produção.

O motor é uma primeira implementação conservadora. A aprovação de uma comparação exige ainda revisão substantiva do desenho epidemiológico; o status não substitui avaliação científica. Os testes cross-country usam metadados sintéticos controlados para verificar o comportamento lógico do motor. Eles **não** demonstram equivalência epidemiológica real entre países nem validam bases nacionais.

## Proveniência e resultados

A criação de um `ResultadoComparacao` verifica se as fontes citadas pelos metadados estão registradas e se o país de cada fonte corresponde ao país do indicador. A cadeia de transformações é validada em ordem: cada entrada deve apontar para uma fonte declarada ou para a saída de uma transformação anterior. IDs de fontes duplicados, entradas desconhecidas e saídas conflitantes são rejeitados. Os parâmetros são validados como valores JSON, rejeitam NaN e infinito e são congelados recursivamente para impedir alterações posteriores. O hash de saída, quando informado, deve ser SHA-256 hexadecimal com 64 caracteres; o pacote valida o formato, mas não calcula o hash nem verifica o arquivo.

Quando a avaliação contém restrições, o padrão é bloquear. A função `exigir_comparabilidade` só aceita uma avaliação `COM_RESTRICOES` quando o chamador informa `permitir_restricoes=True` e fornece justificativa não vazia. Essa justificativa é registrada em `ResultadoComparacao.limitations` quando a comparação é criada por `criar_resultado_comparacao`. O mecanismo não autoriza `NAO_COMPARAVEL` nem metadados essenciais ausentes.

## Chile: fonte identificada, adaptador bloqueado

O DEIS/MINSAL mantém dados abertos de egresos hospitalarios por comuna de residência para 2001–2023, conforme sua FAQ oficial. A página de sistemas também publica estruturas, formulários e esquemas do IEEH por ano. O acesso operacional ao sistema de registro e às bases detalhadas pode exigir credenciais; a documentação histórica descreve importação/exportação por meio de sistema autenticado.

Fontes oficiais consultadas:

- FAQ DEIS: https://deis.minsal.cl/faqs/
- Sistemas de informação DEIS: https://deis.minsal.cl/sistemas/
- Norma Técnica 235 / IEEH: https://repositoriodeis.minsal.cl/ContenidoSitioWeb2020/EstandaresNormativa/NORMA_TECNICA_235_DECRETO_EXENTO_58_SSP_2023.pdf
- Catálogo de dados abertos DEIS: https://deis.minsal.cl/inicio-prueba/

**Bloqueio técnico registrado:** a descoberta confirma a existência das bases e da documentação, mas não foi possível validar, nesta implementação, um arquivo público concreto com esquema, colunas, códigos territoriais, licença e condições de uso suficientes para construir um adaptador reproduzível. Por isso, nenhum leitor DEIS foi criado e nenhuma coluna ou URL de download foi presumida. O adaptador permanece **NÃO IMPLEMENTADO**.

A unidade chilena deve permanecer como `egreso hospitalario`; não é convertida em AIH. Uma comparação entre AIH/SIH e egresos DEIS será recusada pelo motor quando a unidade de evento diferir.

## Identidade territorial

A chave contextual de um território é país + sistema de codificação + código original + versão territorial. O código é mantido como texto, preservando zeros à esquerda. O contrato não cria hierarquias, equivalências históricas ou datas administrativas que não tenham sido fornecidas pela fonte.

## Interface de adaptadores

A interface mínima `AdaptadorNacional` define país, fonte, unidade do evento, sistema de códigos e o método de conversão para `Fluxo`. `AdaptadorSIH` implementa essa interface sem remover nem alterar a função histórica `adaptar_fluxos_sih`. Nenhum adaptador chileno é declarado: a interface é um contrato, não uma afirmação de cobertura nacional.
