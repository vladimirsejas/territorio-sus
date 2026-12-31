# Cobertura latino-americana: fluxos de residência e atendimento

## Critério de inclusão

Um país só pode ser integrado ao cálculo origem–destino quando uma fonte oficial e reutilizável disponibilizar, no mesmo registro hospitalar (ou por vínculo oficial inequívoco), o território de residência do paciente e o território do estabelecimento onde ocorreu o egresso. O arquivo e seu dicionário devem confirmar os nomes e significados das colunas, códigos, separador, codificação e licença. Um relatório agregado por hospital ou por residência, sem as duas geografias no mesmo registro, não permite reconstruir fluxos.

O período deve ser escolhido pelo usuário. Nenhum adaptador deve impor um intervalo máximo de anos. Códigos de residência ausente, ignorada, exterior ou não classificável precisam permanecer em categorias explícitas e ser contabilizados separadamente; nunca podem desaparecer por descarte silencioso.

## Países integrados e situação

| País | Situação | Fonte / observação |
|---|---|---|
| Brasil | Implementado | SIH/SUS: `MUNIC_RES` (residência) e `MUNIC_MOV` (local de internação/movimentação), com semântica distinta preservada. |
| Equador | Implementado | INEC, Registro Estadístico de Egresos Hospitalarios 2025: `prov_res`/`cant_res` (residência) e `prov_ubi`/`cant_ubi` (hospital), CSV separado por vírgula, códigos DPA 2025, licença CC-BY-4.0. Residência no exterior usa `88`/`8800`. Validado fora da CI com o arquivo oficial baixado manualmente (ver abaixo). |
| México | Implementado (nível estadual, só Secretaría de Salud) | SAEH Secretaría de Salud, série 2008–2024 do INSP: `entidad` = entidade de residência habitual; `clues` = identificador do estabelecimento, ligado à entidade do hospital pelo catálogo CLUES da DGIS; `anio_base` = ano da base; `afecprin` = código CIE-10 da reseleção da afección principal. Categorias especiais de residência são mantidas separadas. |
| Chile | Não integrado | O DEIS 2022 já tem adaptador, mas a base aberta validada registra comuna de residência e não fornece localidade do estabelecimento onde ocorreu a internação. Não há vínculo oficial no arquivo usado que permita derivar a comuna de atendimento. Logo, o adaptador DEIS não pode produzir uma matriz residência × atendimento; ele permanece útil para análise por residência. |

## Pesquisa de outros países

A pesquisa considerou a existência de arquivos abertos oficiais e a presença simultânea de residência e local de atendimento. Os casos abaixo não foram integrados porque a informação pública encontrada é agregada, não é uma base aberta de registros de egresso com as duas geografias, ou não disponibiliza o dicionário/arquivo necessário para comprovar a correspondência.

| País | Resultado da pesquisa | Motivo para não integrar | Fonte oficial |
|---|---|---|---|
| Argentina | Não elegível com a publicação aberta identificada | A página DEIS oferece arquivos CSV de defunciones e nacidos vivos. Egresos hospitalarios aparecem em publicações e tabelas agregadas por jurisdição de residência/ocorrência, não como microdados abertos com ambas as localidades no mesmo registro. | https://www.argentina.gob.ar/salud/deis/datos |
| Bolívia | Não elegível com a publicação aberta identificada | O SNIS publica indicadores e relatórios de egresos hospitalarios, mas não foi localizado arquivo aberto individual com município de residência e município do estabelecimento. | https://snis.minsalud.gob.bo/ |
| Colômbia | Não elegível | O conjunto RIPS público consultado no Portal Nacional de Datos Abiertos tem licença Creative Commons Attribution-ShareAlike 4.0 e somente `departamento`, `municipio`, `a_o`, `tipoatencion`, `diagnostico` e `numeroatenciones`. É agregado e não distingue residência do paciente e localização do prestador. A norma técnica RIPS prevê campos de residência e código do prestador em registros administrativos, mas isso não significa que esses campos estejam presentes no conjunto aberto publicado. | https://www.datos.gov.co/Salud-y-Protecci-n-Social/Registros-Individuales-de-Prestaci-n-de-Servicios-/4k9h-8qiu ; https://www.minsalud.gov.co/Anexos_Normatividad_Nuevo/Documento%20tecnico%201-FEV-RIPS.pdf |
| Costa Rica | Não elegível com a documentação pública identificada | A CCSS publica séries CSV/XLSX/XML/JSON de egresos hospitalarios, mas a página pública consultada não documenta uma variável de residência do paciente vinculada à localidade do hospital. Sem dicionário e microdados que confirmem as duas geografias, não é possível gerar fluxos. | https://www.ccss.sa.cr/index.php/ivm-pensiones/revista-juridica/revista-juridica/estadisticas-salud |
| Cuba | Não integrado | Não foi localizado, nas fontes oficiais consultadas, arquivo aberto de egresos em nível de registro que contenha residência e local do estabelecimento. Publicações estatísticas agregadas não permitem reconstruir origem–destino. | https://www.onei.gob.cu/ |
| El Salvador | Não elegível | O SIMMOW registra egresos e residência para fins estatísticos, mas as publicações públicas identificadas são boletins, indicadores e relatórios; não foi localizado arquivo aberto de microdados com residência e localização do hospital. | https://www.salud.gob.sv/unidad-de-estadistica-e-informacion/ ; https://asp.salud.gob.sv/estadisticas.asp |
| Guatemala | Não elegível | Formulários oficiais de estatísticas hospitalares capturam identificação territorial do centro hospitalar e lugar de residência habitual. Porém, não foi localizado arquivo aberto de registros individuais com essas duas geografias; os materiais públicos encontrados são formulários, fichas técnicas e estatísticas agregadas. | https://www.ine.gob.gt/sistema/uploads/2014/01/10/pN2vpObWSa1byL9F4w8LXU9C8qyNfuRY.pdf |
| Haiti | Não integrado | Não foi localizado conjunto oficial aberto de egresos com residência e localização do hospital, nem dicionário que permita validar essas duas dimensões. | https://mspp.gouv.ht/ |
| Honduras | Não elegível | A fonte pública localizada apresenta diretório de hospitais, mas não uma base aberta de egresos com município de residência e município do estabelecimento por registro. | https://salud.gob.hn/regiones.html |
| Nicarágua | Não elegível | O MINSA informa publicação de estatísticas agregadas em níveis nacional, SILAIS e municipal. Não foi localizado arquivo aberto de registros de egresso com as duas geografias. | https://minsa.gob.ni/index.php/entidades/planificaci%C3%B3n-desarrollo |
| Panamá | Não elegível | O conjunto aberto HNJRE contém estatísticas de pacientes hospitalizados por sala para um hospital e ano, sem variável de município de residência do paciente. | https://www.datosabiertos.gob.pa/dataset/hnjre-egresos-hospitalarios |
| Paraguai | Não elegível | O portal aberto DIGIES descreve bases públicas de eventos vitais; o SEGHOSP é sistema operacional de egresos e não foi localizado arquivo aberto com os registros e as duas geografias. A migração progressiva ao HIS e a exigência de identidade eletrônica reforçam que não se trata de uma base pública aberta para este uso. | https://digies.mspbs.gov.py/datos-abiertos/ ; https://digies.mspbs.gov.py/enlaces-a-sistemas/ ; https://digies.mspbs.gov.py/resoluciones/ |
| Peru | Não elegível | O MINSA publica compêndios e tabelas de egresos que incluem residência habitual, mas as fontes abertas localizadas são relatórios agregados e não registros abertos com o local do estabelecimento em cada egresso. | https://bvs.minsa.gob.pe/local/minsa/2742/doc-E3.pdf ; https://repositorio.minsa.gob.pe/handle/MINSA/78086 |
| República Dominicana | Não integrado | O portal oficial de dados abertos consultado não apresentou conjunto de egresos hospitalares com microdados e duas geografias. Não foi possível confirmar arquivo e dicionário elegíveis. | https://datosabiertos.msp.gob.do/ |
| Uruguai | Não elegível para fluxos | O Registro Nacional de Egresos Hospitalarios está aberto em CSV, mas a resposta oficial do MSP descreve o arquivo com `anio`, `sector`, `sexo`, `grupoetario`, `region` (residência), `dp` e `ce`. O órgão informa que as variáveis são agregadas para proteger a identidade; não há localização do estabelecimento. | https://catalogodatos.gub.uy/dataset/ministerio-de-salud-publica-registro-nacional-de-egresos-hospitalarios ; https://www.gub.uy/ministerio-salud-publica/sites/ministerio-salud-publica/files/2026-01/Notificaci%C3%B3n%20respuesta%20ref.%203-8721-2025_removed%20%281%29.pdf |
| Venezuela | Não integrado | Não foi localizado arquivo oficial aberto de egresos hospitalares com as duas geografias e documentação de variáveis/licença que permitisse validação. | http://www.mpps.gob.ve/ |

## Validação do Equador

A CI não consegue baixar o arquivo do INEC (o portal recusa acesso automatizado), então os testes da CI usam registros sintéticos. A validação com dados reais foi feita em 31/12/2026, fora da CI, com os ZIPs baixados manualmente da [página oficial](https://www.ecuadorencifras.gob.ec/camas-y-egresos-hospitalarios/):

- dados: SHA-256 `50a2b9af4449dc377ca6ff3e420152d8f3d4f877f3602e65f70d51694774cb32`;
- dicionário: SHA-256 `083afd7104f57fd69e157ae4effdeb17edbea9f42ee3acc2f12b9f38b8a02150`;
- 1.146.181 registros lidos; 596 de moradores no exterior; nenhum código de cantão do hospital fora da DPA 2025;
- 90,2% dos egressos de moradores do país ocorreram na própria província;
- internações de moradores, atendidas dentro e atendimentos por província conferidos com uma contagem independente, sem divergências.

O percentual não mede acesso individual nem qualidade: é a distribuição dos episódios entre residência e hospital. Anos diferentes de 2025 ainda não foram conferidos.

## México

Fonte oficial: [SAEH Secretaría de Salud 2008–2024, RIISP/INSP](https://riisp.insp.mx/nada/index.php/catalog/18). Dicionário de `entidad`: https://riisp.insp.mx/nada/index.php/catalog/18/variable/F1/V18?name=ENTIDAD. Dicionário de `clues`: https://riisp.insp.mx/nada/index.php/catalog/18/variable/V4. Dicionário de `afecprin`: https://riisp.insp.mx/nada/index.php/catalog/18/variable/V45. Dicionário de `anio_base`: https://riisp.insp.mx/nada/index.php/catalog/18/variable/F1/V3?name=anio_base. Catálogo CLUES: https://www.dgis.salud.gob.mx/contenidos/intercambio/clues_gobmx.html.

Arquivo setorial conferido em 31/12/2026 (`egresos_sectorial_2024.csv`, de repodatos.atdt.gob.mx, SHA-256 `14e026f0782ecfbd51b798abbbd1f7e8dad9be028ab0e90bb65e782895ffeb0e`, 5.877.494 registros): não há coluna de residência. A coluna `cedocve` coincide com o estado do hospital no catálogo CLUES em todos os 5.662.191 registros comparáveis; portanto este arquivo **não** permite calcular fluxos e não é usado.

A base usada é a série SAEH da Secretaría de Salud compilada pelo INSP (https://riisp.insp.mx/nada/index.php/catalog/18). O dicionário oficial identifica `entidad` como **entidade de residência habitual** e apresenta as categorias: 01–32 (entidades federativas), 37 (Estados Unidos de América), 38 (Resto de América Latina), 39 (Otro continente), 77 (Se ignora), 88 (No aplica) e 99 (No especificado). Portanto, não é correto agrupar todos os códigos especiais como se tivessem o mesmo significado. O adaptador mantém contagens específicas para cada um.

No arquivo Egresos, `clues` é a chave única do estabelecimento de saúde; o estado do hospital é obtido pelo catálogo CLUES oficial da DGIS. `afecprin` é a reseleção da afección principal em CIE-10. `anio_base` é o ano da base, documentado de 2008 a 2024 na versão consultada. O código não limita os anos solicitados: processa os anos efetivamente presentes nos arquivos fornecidos.

O catálogo DGIS é publicado em XLSX na página https://www.dgis.salud.gob.mx/contenidos/intercambio/clues_gobmx.html; para a interface atual do comando, exporte-o como CSV com as colunas `clues`, `clave_entidad` e `nombre_entidad`. A DGIS declara que as variáveis CLUES são abertas a todo o setor saúde e não têm restrições de uso.

O RIISP permite download gratuito e autoriza o uso sob condição de citação. A página registra direitos reservados INSP-UISP 2022 e não declara licença CC-BY para esta base. A forma de citação publicada está transcrita no README. O INSP também exclui responsabilidade pela interpretação e aplicação dos resultados.

A conferência descritiva do arquivo integral registrada acima não equivale à execução integral do pipeline de análise. O teste de integração automatizado usa apenas registros sintéticos; nenhum dado real SAEH ou CLUES é versionado no repositório.

## Limitações de interpretação

Um egresso hospitalar é um episódio, não uma pessoa única. A comparação de fluxos mede a distribuição territorial de episódios de internação e não migração residencial, acesso individual ou necessidade clínica. Diferenças entre países em cobertura institucional, definição de egresso, setor incluído, residência ignorada e geografia devem permanecer explícitas nos metadados e na proveniência.
