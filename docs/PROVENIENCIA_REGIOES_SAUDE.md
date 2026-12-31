# Proveniência da tabela de Regiões de Saúde

## Estado da investigação — 31/12/2026

**Situação: fonte institucional relacionada identificada; proveniência exata do CSV empacotado ainda não certificada.**

O histórico do repositório informa que `territorio_sus/dados/regioes_saude.csv` foi montado a partir da base territorial do DATASUS. O commit que introduziu o arquivo (`f04895cd1ef38c9ad5a826fdc09610027dbcd53e`, 14/12/2026) não registra URL, nome do arquivo de origem, data de extração, versão ou hash da fonte. Portanto, não é possível afirmar, apenas com o histórico Git, qual extração específica originou o CSV atual.

## Fonte institucional relacionada localizada

Em 02/07/2024, o Ministério da Saúde divulgou o Painel de Macrorregiões e Regiões de Saúde, desenvolvido pela SEIDIGI/DEMAS e pela Secretaria-Executiva/DGIP, com suporte do DATASUS. A notícia informa que os dados também foram disponibilizados no Portal de Dados Abertos e que as tabelas completas podem ser baixadas em XLSX e CSV:

- Notícia do Ministério da Saúde: https://www.gov.br/saude/pt-br/assuntos/noticias/2024/julho/lancado-painel-de-macrorregioes-e-regioes-de-saude-para-apoiar-a-gestao-do-sus
- Painel LocalizaSUS indicado na notícia: https://infoms.saude.gov.br/extensions/SEIDIGI_DEMAS_MACRORREGIOES/SEIDIGI_DEMAS_MACRORREGIOES.html

A documentação pública do catálogo da Plataforma de Dados Desidentificados do Cidacs descreve o conjunto **“Municípios segundo Macrorregiões e Regiões de Saúde do Brasil - 2025”** como composição de 120 macrorregiões e 439 regiões de saúde, atualizada em 25/04/2025, cuja fonte é o Departamento de Gestão Interfederativa e Participativa (DGIP) da Secretaria-Executiva do Ministério da Saúde:

- Catálogo PDD/Cidacs: https://pdd.cidacs.org/bases
- Registro do conjunto e descrição: https://pdd.cidacs.org/bases (seção “Municípios segundo Macrorregiões e Regiões de Saúde do Brasil - 2025”)
- Resolução CIT nº 1, de 29/09/2011, e Decreto nº 7.508, de 28/06/2011, são indicados nessa documentação como marcos normativos da organização das Regiões de Saúde.

A página do catálogo é uma fonte secundária de documentação e atribui a origem do conjunto ao DGIP. Ela não prova que o arquivo atualmente empacotado neste repositório seja uma cópia dessa versão.

## O que foi verificado no arquivo empacotado

Os testes estruturais verificam que o CSV possui os campos `municipio`, `regiao` e `uf`, códigos municipais textuais com seis dígitos, ausência de códigos municipais duplicados e coerência entre o sufixo do rótulo regional e a UF. A fotografia estrutural observada contém 5.572 códigos, 27 UFs e 439 rótulos regionais.

Essas verificações não certificam:
- que os 5.572 códigos correspondam exclusivamente a municípios oficiais;
- que a composição corresponda exatamente à versão DGIP de 25/04/2025;
- que o arquivo seja a extração de junho de 2026 mencionada em outros materiais;
- que a regionalização esteja vigente para qualquer ano específico;
- que os nomes e códigos tenham sido reproduzidos sem transformação.

## Procedimento necessário para certificação

Antes de declarar a proveniência concluída, é necessário obter o arquivo-fonte original (ou a exportação oficial do painel/Portal de Dados Abertos) e:

1. registrar URL direta do recurso, título do conjunto, órgão responsável, data de atualização e data de download;
2. guardar o arquivo original sem alterações e calcular seu SHA-256;
3. documentar as transformações aplicadas para gerar as três colunas atuais;
4. comparar os códigos e vínculos município–região com o CSV empacotado;
5. registrar diferenças, inclusões, exclusões e alterações de nomes;
6. registrar a versão territorial e o intervalo de validade, se a fonte os fornecer.

Até essa reconciliação, a tabela permanece **estruturalmente testada, mas com proveniência exata não certificada**. Não atribuir a ela uma versão de junho de 2026 ou a versão DGIP de abril de 2025 sem comprovação documental e comparação do conteúdo.
