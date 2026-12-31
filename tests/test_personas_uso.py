"""Testes de aceitação orientados por personas.

As personas são perspectivas de uso fictícias, não usuários reais nem evidência
de usabilidade. Cada cenário verifica um comportamento observável da API.
"""
import pytest

from territorio_sus import (
    AvaliacaoComparabilidade,
    CorrespondenciaTerritorial,
    RegistroCorrespondencias,
    Territorio,
    TipoRelacaoTerritorial,
    VinculoTerritorial,
    validar_correspondencia,
)


def territorio(codigo, nome, sistema="IBGE", versao="2022", pais="BR"):
    return Territorio(
        country_code=pais,
        territory_id=codigo,
        territory_name=nome,
        territory_type="municipio",
        territorial_version=versao,
        code_system=sistema,
        source="cadastro de teste",
    )


def correspondencia(links, **alteracoes):
    dados = dict(
        correspondence_id="teste-personas",
        source_country_code="BR",
        target_country_code="BR",
        source_code_system="IBGE",
        target_code_system="IBGE",
        source_territorial_version="2010",
        target_territorial_version="2022",
        relationship=TipoRelacaoTerritorial.AGREGACAO,
        method="vinculo documentado para teste",
        source="fonte fictícia de teste",
        links=tuple(links),
        evidence="evidência sintética criada exclusivamente para testes",
    )
    dados.update(alteracoes)
    return CorrespondenciaTerritorial(**dados)


# Ana — pesquisadora: precisa agregar unidades sem perder a identidade dos vínculos.
def test_persona_pesquisadora_registra_agregacao_de_varios_municipios():
    item = correspondencia((
        VinculoTerritorial("3500105", "3500105"),
        VinculoTerritorial("3500204", "3500105"),
    ))
    origem = (
        territorio("3500105", "Município A", versao="2010"),
        territorio("3500204", "Município B", versao="2010"),
    )
    destino = (territorio("3500105", "Município agregado"),)

    assert validar_correspondencia(item, origem, destino) is item
    assert len(item.links) == 2
    assert {v.target_territory_id for v in item.links} == {"3500105"}


# Marcos — analista público: precisa cadastrar e recuperar uma relação sem
# depender de detalhes internos ou perder os códigos originais.
def test_persona_analista_publico_consegue_salvar_e_recuperar_correspondencia():
    item = correspondencia((VinculoTerritorial("000123", "000456"),))
    registro = RegistroCorrespondencias().adicionar(item)
    recuperado = RegistroCorrespondencias.de_json(registro.para_json())

    assert recuperado.obter("teste-personas").links[0].source_territory_id == "000123"
    assert recuperado == registro


# Beatriz — cientista de dados: tenta entradas adversariais e inconsistências.
@pytest.mark.parametrize("peso", [-0.5, float("nan"), float("inf"), True])
def test_persona_cientista_rejeita_pesos_invalidos(peso):
    with pytest.raises(ValueError, match="weight"):
        VinculoTerritorial("A", "B", peso)


def test_persona_cientista_rejeita_codigo_duplicado_no_cadastro():
    item = correspondencia((VinculoTerritorial("A", "X"),))
    origem = (
        territorio("A", "Município A", versao="2010"),
        territorio("A", "Município A duplicado", versao="2010"),
    )
    destino = (territorio("X", "Região X"),)

    with pytest.raises(ValueError, match="Código territorial duplicado"):
        validar_correspondencia(item, origem, destino)


def test_persona_cientista_rejeita_sistema_de_codigos_incompativel():
    item = correspondencia((VinculoTerritorial("A", "X"),))
    origem = (territorio("A", "Município A", sistema="OUTRO", versao="2010"),)
    destino = (territorio("X", "Região X"),)

    with pytest.raises(ValueError, match="Sistema de códigos incompatível"):
        validar_correspondencia(item, origem, destino)


# Roberto — avaliador metodológico: precisa rastrear método, fonte e evidência.
def test_persona_avaliador_encontra_proveniencia_declarada():
    item = correspondencia(
        (VinculoTerritorial("A", "X"),),
        method="correspondência baseada em documento técnico",
        source="Documento técnico fictício, seção 2",
        evidence="Tabela 1; referência sintética para teste",
    )

    assert item.method.startswith("correspondência baseada")
    assert item.source.endswith("seção 2")
    assert item.evidence.startswith("Tabela 1")


def test_persona_avaliador_nao_consegue_omitir_metodo_ou_fonte():
    with pytest.raises(ValueError, match="method"):
        correspondencia((VinculoTerritorial("A", "X"),), method=" ")
    with pytest.raises(ValueError, match="source"):
        correspondencia((VinculoTerritorial("A", "X"),), source=" ")


# Patrícia — gestora: precisa de uma decisão de comparabilidade legível e explícita.
def test_persona_gestora_registra_comparabilidade_condicional_com_justificativa():
    avaliacao = AvaliacaoComparabilidade(
        status="CONDITIONALLY_COMPARABLE",
        justification="A definição é compatível, mas a cobertura territorial difere.",
        dimensions_checked=("definição", "cobertura territorial"),
    )

    assert avaliacao.status == "CONDITIONALLY_COMPARABLE"
    assert len(avaliacao.dimensions_checked) == 2
    assert "cobertura territorial" in avaliacao.justification


# Lucas — estudante iniciante: usa somente a API pública documentada e precisa
# distinguir ausência de registro de um resultado vazio.
def test_persona_estudante_usa_api_publica_e_recebe_keyerror_para_id_inexistente():
    registro = RegistroCorrespondencias()

    assert registro.listar() == ()
    with pytest.raises(KeyError):
        registro.obter("nao-existe")


def test_persona_estudante_importa_api_publica_e_faz_ciclo_json():
    item = correspondencia((VinculoTerritorial("A", "X"),))
    registro = RegistroCorrespondencias((item,))

    assert RegistroCorrespondencias.de_json(registro.para_json()) == registro
