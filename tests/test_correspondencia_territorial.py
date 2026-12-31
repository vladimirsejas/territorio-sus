import pytest

from territorio_sus import (
    CorrespondenciaTerritorial,
    ReferenciaTerritorial,
    TipoRelacaoTerritorial,
    VinculoTerritorial,
    Territorio,
    validar_correspondencia,
)


def correspondence(**changes):
    values = dict(
        correspondence_id="ibge-2010-2022",
        source_country_code="BR",
        target_country_code="BR",
        source_code_system="IBGE",
        target_code_system="IBGE",
        source_territorial_version="2010",
        target_territorial_version="2022",
        relationship=TipoRelacaoTerritorial.EQUIVALENCIA,
        method="official_code_crosswalk",
        source="IBGE",
        links=(VinculoTerritorial("3500105", "3500105"),),
    )
    values.update(changes)
    return CorrespondenciaTerritorial(**values)


def territory(code, *, country="BR", system="IBGE", version="2010"):
    return Territorio(
        country, code, f"Território {code}", "municipio",
        territorial_version=version, code_system=system,
    )


def test_territorial_reference_identity_includes_country_system_code_and_version():
    a = ReferenciaTerritorial("BR", "IBGE", "001", "2022")
    b = ReferenciaTerritorial("CL", "DEIS", "001", "2022")
    c = ReferenciaTerritorial("BR", "IBGE", "001", "2010")
    assert len({a.identity_key, b.identity_key, c.identity_key}) == 3


def test_territorial_reference_normalizes_country_code():
    assert ReferenciaTerritorial("br", "IBGE", "001", "2022").country_code == "BR"


def test_exact_equivalence_requires_one_to_one_links():
    item = correspondence(links=(VinculoTerritorial("A", "X"), VinculoTerritorial("B", "Y")))
    assert item.relationship is TipoRelacaoTerritorial.EQUIVALENCIA


@pytest.mark.parametrize("links", [
    (VinculoTerritorial("A", "X"), VinculoTerritorial("A", "Y")),
    (VinculoTerritorial("A", "X"), VinculoTerritorial("B", "X")),
])
def test_exact_equivalence_rejects_one_to_many_and_many_to_one(links):
    with pytest.raises(ValueError, match="um-para-um"):
        correspondence(links=links)


def test_aggregation_can_map_many_source_territories_to_one_target():
    item = correspondence(
        relationship=TipoRelacaoTerritorial.AGREGACAO,
        links=(VinculoTerritorial("A", "X"), VinculoTerritorial("B", "X")),
    )
    assert len(item.links) == 2


def test_disaggregation_can_use_explicit_weights_and_weight_basis():
    item = correspondence(
        relationship=TipoRelacaoTerritorial.DESAGREGACAO,
        links=(VinculoTerritorial("A", "X", 0.4), VinculoTerritorial("A", "Y", 0.6)),
        method="population_weighted_crosswalk", weight_basis="resident_population_2022",
    )
    assert sum(link.weight for link in item.links) == pytest.approx(1.0)


def test_weighted_mapping_requires_weight_basis():
    with pytest.raises(ValueError, match="weight_basis"):
        correspondence(
            relationship=TipoRelacaoTerritorial.INTERPOLACAO,
            links=(VinculoTerritorial("A", "X", 0.5),),
        )


def test_weighted_mapping_requires_all_links_to_have_weights():
    with pytest.raises(ValueError, match="Todos os vínculos"):
        correspondence(
            relationship=TipoRelacaoTerritorial.INTERPOLACAO,
            links=(VinculoTerritorial("A", "X", 0.5), VinculoTerritorial("A", "Y")),
            weight_basis="area",
        )


@pytest.mark.parametrize("weight", [-0.1, float("nan"), float("inf"), True])
def test_invalid_weights_are_rejected(weight):
    with pytest.raises(ValueError, match="weight"):
        VinculoTerritorial("A", "X", weight)


def test_duplicate_links_are_rejected():
    with pytest.raises(ValueError, match="duplicado"):
        correspondence(
            relationship=TipoRelacaoTerritorial.AGREGACAO,
            links=(VinculoTerritorial("A", "X"), VinculoTerritorial("A", "X")),
        )


def test_correspondence_requires_nonempty_links():
    with pytest.raises(ValueError, match="não pode ser vazio"):
        correspondence(links=())


def test_correspondence_rejects_unknown_relationship_type():
    with pytest.raises(ValueError, match="TipoRelacaoTerritorial"):
        correspondence(relationship="EQUIVALENCIA")


def test_correspondence_preserves_country_and_version_context():
    item = correspondence(
        source_country_code="cl", target_country_code="cl",
        source_code_system="DEIS", target_code_system="DEIS",
        source_territorial_version="2017", target_territorial_version="2024",
    )
    assert item.source_country_code == "CL"
    assert item.target_territorial_version == "2024"


def test_validates_correspondence_against_territory_registries():
    item = correspondence()
    source = territory("3500105", version="2010")
    target = territory("3500105", version="2022")
    assert validar_correspondencia(item, (source,), (target,)) is item


def test_registry_validation_rejects_missing_source_or_target_code():
    item = correspondence()
    source = territory("3500204")
    target = territory("3500105", version="2022")
    with pytest.raises(ValueError, match="origem: 3500105"):
        validar_correspondencia(item, (source,), (target,))


def test_registry_validation_rejects_wrong_territorial_version():
    item = correspondence()
    source = territory("3500105", version="2011")
    target = territory("3500105", version="2022")
    with pytest.raises(ValueError, match="Versão territorial incompatível"):
        validar_correspondencia(item, (source,), (target,))


def test_registry_validation_rejects_duplicate_territory_codes():
    item = correspondence()
    source_a = territory("3500105")
    source_b = Territorio("BR", "3500105", "Duplicado", "municipio", territorial_version="2010", code_system="IBGE")
    target = territory("3500105", version="2022")
    with pytest.raises(ValueError, match="Código territorial duplicado"):
        validar_correspondencia(item, (source_a, source_b), (target,))


@pytest.mark.parametrize("kwargs, mensagem", [
    ({"country": "CL"}, "País incompatível"),
    ({"system": "OUTRO"}, "Sistema de códigos incompatível"),
    ({"version": "2011"}, "Versão territorial incompatível"),
])
def test_registry_validation_rejects_incompatible_source_context(kwargs, mensagem):
    item = correspondence()
    source = territory("3500105", **kwargs)
    target = territory("3500105", version="2022")
    with pytest.raises(ValueError, match=mensagem):
        validar_correspondencia(item, (source,), (target,))


def test_partial_correspondence_is_structurally_valid():
    item = correspondence(
        relationship=TipoRelacaoTerritorial.AGREGACAO,
        links=(VinculoTerritorial("A", "X"),),
    )
    source = (territory("A"), territory("B"))
    target = (territory("X", version="2022"), territory("Y", version="2022"))
    assert validar_correspondencia(item, source, target) is item


def test_unused_destination_is_not_a_structural_error():
    item = correspondence(links=(VinculoTerritorial("A", "X"),))
    source = (territory("A"),)
    target = (territory("X", version="2022"), territory("Y", version="2022"))
    assert validar_correspondencia(item, source, target) is item


def test_zero_weight_is_valid_and_not_reinterpreted():
    item = correspondence(
        relationship=TipoRelacaoTerritorial.DESAGREGACAO,
        method="documented allocation",
        weight_basis="documented basis",
        links=(VinculoTerritorial("A", "X", 0.0),),
    )
    assert item.links[0].weight == 0.0


def test_large_finite_weight_is_structurally_valid():
    link = VinculoTerritorial("A", "X", 1e200)
    assert link.weight == 1e200


def test_leading_zeroes_are_preserved_in_territory_identifiers():
    item = correspondence(links=(VinculoTerritorial("000123", "000456"),))
    assert item.links[0].source_territory_id == "000123"
    assert item.links[0].target_territory_id == "000456"


def test_interpolation_accepts_multiple_weighted_links_without_claiming_validity():
    item = correspondence(
        relationship=TipoRelacaoTerritorial.INTERPOLACAO,
        method="documented interpolation",
        weight_basis="documented basis",
        links=(VinculoTerritorial("A", "X", 0.25), VinculoTerritorial("A", "Y", 0.75)),
    )
    assert len(item.links) == 2



def test_agregacao_soma_quantidades_por_territorio_destino():
    from territorio_sus import agregar_valores

    item = correspondence(
        relationship=TipoRelacaoTerritorial.AGREGACAO,
        links=(VinculoTerritorial("A", "X"), VinculoTerritorial("B", "X"),
               VinculoTerritorial("C", "Y")),
    )
    assert agregar_valores({"A": 10, "B": 15, "C": 7}, item) == {"X": 25.0, "Y": 7.0}


def test_agregacao_rejeita_origem_com_mais_de_um_destino():
    from territorio_sus import agregar_valores

    item = correspondence(
        relationship=TipoRelacaoTerritorial.AGREGACAO,
        links=(VinculoTerritorial("A", "X"), VinculoTerritorial("A", "Y")),
    )
    with pytest.raises(ValueError, match="no máximo um destino"):
        agregar_valores({"A": 10}, item)


def test_agregacao_rejeita_valor_de_origem_ausente():
    from territorio_sus import agregar_valores

    item = correspondence(
        relationship=TipoRelacaoTerritorial.AGREGACAO,
        links=(VinculoTerritorial("A", "X"),),
    )
    with pytest.raises(ValueError, match="Valor ausente"):
        agregar_valores({}, item)


def test_redistribuicao_ponderada_preserva_total_da_origem():
    from territorio_sus import redistribuir_valores

    item = correspondence(
        relationship=TipoRelacaoTerritorial.DESAGREGACAO,
        method="explicit_conservative_weights",
        weight_basis="documented_example",
        links=(VinculoTerritorial("A", "X", 0.25),
               VinculoTerritorial("A", "Y", 0.75)),
    )
    result = redistribuir_valores({"A": 100}, item)
    assert result == {"X": 25.0, "Y": 75.0}
    assert sum(result.values()) == pytest.approx(100.0)


def test_redistribuicao_rejeita_pesos_que_nao_somam_um():
    from territorio_sus import redistribuir_valores

    item = correspondence(
        relationship=TipoRelacaoTerritorial.INTERPOLACAO,
        method="explicit_weights",
        weight_basis="documented_example",
        links=(VinculoTerritorial("A", "X", 0.2),
               VinculoTerritorial("A", "Y", 0.5)),
    )
    with pytest.raises(ValueError, match="devem somar 1"):
        redistribuir_valores({"A": 100}, item)


def test_redistribuicao_de_varias_origens_acumula_no_destino():
    from territorio_sus import redistribuir_valores

    item = correspondence(
        relationship=TipoRelacaoTerritorial.INTERPOLACAO,
        method="explicit_weights",
        weight_basis="documented_example",
        links=(VinculoTerritorial("A", "X", 0.5),
               VinculoTerritorial("A", "Y", 0.5),
               VinculoTerritorial("B", "X", 1.0)),
    )
    assert redistribuir_valores({"A": 100, "B": 20}, item) == {
        "X": 70.0, "Y": 50.0
    }


def test_aplicar_correspondencia_transfere_equivalencia():
    from territorio_sus import aplicar_correspondencia

    item = correspondence()
    assert aplicar_correspondencia({"3500105": 42}, item) == {"3500105": 42.0}


@pytest.mark.parametrize("valor", [float("nan"), float("inf"), True, "10"])
def test_operacoes_numericas_rejeitam_valores_invalidos(valor):
    from territorio_sus import agregar_valores

    item = correspondence(
        relationship=TipoRelacaoTerritorial.AGREGACAO,
        links=(VinculoTerritorial("A", "X"),),
    )
    with pytest.raises(ValueError):
        agregar_valores({"A": valor}, item)


@pytest.mark.parametrize("operation", ["agregar", "redistribuir", "equivalencia"])
def test_numeric_correspondence_rejects_origin_values_without_links(operation):
    from territorio_sus import agregar_valores, redistribuir_valores, aplicar_correspondencia

    if operation == "agregar":
        item = correspondence(
            relationship=TipoRelacaoTerritorial.AGREGACAO,
            links=(VinculoTerritorial("A", "X"),),
        )
        executar = lambda: agregar_valores({"A": 10, "B": 20}, item)
    elif operation == "redistribuir":
        item = correspondence(
            relationship=TipoRelacaoTerritorial.DESAGREGACAO,
            method="explicit_weights", weight_basis="documented",
            links=(VinculoTerritorial("A", "X", 1.0),),
        )
        executar = lambda: redistribuir_valores({"A": 10, "B": 20}, item)
    else:
        item = correspondence(links=(VinculoTerritorial("A", "X"),))
        executar = lambda: aplicar_correspondencia({"A": 10, "B": 20}, item)

    with pytest.raises(ValueError, match="sem vínculo territorial"):
        executar()
