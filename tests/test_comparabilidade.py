import pytest

from territorio_sus.comparabilidade import (ComparacaoBloqueada, StatusComparabilidade, avaliar_comparabilidade, exigir_comparabilidade)
from territorio_sus.metadados import MetadadosIndicador


def metadata(**changes):
    values = dict(
        country_code="BR",
        concept="hospital discharge count",
        numerator_definition="number of completed hospital discharges",
        denominator_definition="not applicable",
        unit="count",
        event_unit="hospital discharge",
        period="2022",
        age_group="all ages",
        population_coverage="all residents",
        geographic_coverage="national",
        classification_system="ICD-10",
        classification_version="2019",
        source_id="official-source",
        method="administrative record",
        inclusion_criteria="completed discharges",
        exclusion_criteria="none",
        age_standardization="not applicable",
        rate_type="not a rate",
        territorial_version="official-2022",
    )
    values.update(changes)
    return MetadadosIndicador(**values)


def test_equivalent_metadata_is_comparable():
    result = avaliar_comparabilidade(metadata(), metadata())
    assert result.status is StatusComparabilidade.COMPARAVEL


def test_different_denominator_is_not_comparable():
    result = avaliar_comparabilidade(
        metadata(), metadata(denominator_definition="resident population")
    )
    assert result.status is StatusComparabilidade.NAO_COMPARAVEL
    assert "DIFERENCA_DENOMINATOR_DEFINITION" in result.reason_codes


def test_missing_essential_metadata_never_passes_as_comparable():
    result = avaliar_comparabilidade(metadata(source_id=None), metadata())
    assert result.status is StatusComparabilidade.NAO_COMPARAVEL
    assert result.reason_codes == ("METADADOS_ESSENCIAIS_AUSENTES",)


def test_different_periods_are_not_comparable():
    result = avaliar_comparabilidade(metadata(), metadata(period="2023"))
    assert result.status is StatusComparabilidade.NAO_COMPARAVEL


def test_aih_unit_is_not_equal_to_chilean_discharge_unit():
    result = avaliar_comparabilidade(
        metadata(event_unit="AIH"),
        metadata(event_unit="egreso hospitalario", source_id="DEIS-CL", country_code="CL"),
    )
    assert result.status is StatusComparabilidade.NAO_COMPARAVEL


def test_territorial_version_difference_is_restricted():
    result = avaliar_comparabilidade(
        metadata(), metadata(territorial_version="official-2023")
    )
    assert result.status is StatusComparabilidade.COM_RESTRICOES


def test_rejects_wrong_input_type():
    with pytest.raises(TypeError):
        avaliar_comparabilidade({}, metadata())


def test_method_difference_is_reported_as_restriction():
    result = avaliar_comparabilidade(metadata(), metadata(method="different documented method"))
    assert result.status is StatusComparabilidade.COM_RESTRICOES


def test_comparison_guard_allows_only_fully_comparable_metadata():
    exigir_comparabilidade(avaliar_comparabilidade(metadata(), metadata()))


@pytest.mark.parametrize("other", [
    metadata(denominator_definition="resident population"),
    metadata(source_id=None),
    metadata(method="different documented method"),
])
def test_comparison_guard_blocks_restrictions_and_incompatibilities(other):
    with pytest.raises(ComparacaoBloqueada):
        exigir_comparabilidade(avaliar_comparabilidade(metadata(), other))


def test_different_countries_require_explicit_contextual_review():
    result = avaliar_comparabilidade(metadata(country_code="BR"),
                                     metadata(country_code="CL", source_id="DEIS-CL"))
    assert result.status is StatusComparabilidade.COM_RESTRICOES
    assert "DIFERENCA_COUNTRY_CODE" in result.reason_codes
    with pytest.raises(ComparacaoBloqueada):
        exigir_comparabilidade(result)


def test_cross_country_comparison_can_be_authorized_with_documented_justification():
    result = avaliar_comparabilidade(metadata(country_code="BR"),
                                     metadata(country_code="CL", source_id="DEIS-CL"))
    with pytest.raises(ComparacaoBloqueada, match="revisao_contexto_nacional"):
        exigir_comparabilidade(
            result, permitir_restricoes=True,
            justificativa="Definições nacionais revisadas e equivalência operacional documentada.",
        )
    exigir_comparabilidade(
        result, permitir_restricoes=True,
        justificativa="Definições nacionais revisadas e equivalência operacional documentada.",
        transformacoes_aplicadas=("revisao_contexto_nacional",),
    )


def test_restriction_authorization_requires_justification():
    result = avaliar_comparabilidade(metadata(), metadata(method="different documented method"))
    with pytest.raises(ComparacaoBloqueada):
        exigir_comparabilidade(result, permitir_restricoes=True)


@pytest.mark.parametrize("field", ["inclusion_criteria", "exclusion_criteria"])
def test_different_eligibility_criteria_require_restrictions(field):
    result = avaliar_comparabilidade(metadata(), metadata(**{field: "different criteria"}))
    assert result.status is StatusComparabilidade.COM_RESTRICOES
    assert "DIFERENCA_" + field.upper() in result.reason_codes



def test_missing_essential_metadata_cannot_be_authorized_as_restriction():
    result = avaliar_comparabilidade(metadata(source_id=None), metadata())
    with pytest.raises(ComparacaoBloqueada):
        exigir_comparabilidade(
            result, permitir_restricoes=True,
            justificativa="Não há justificativa que substitua metadados essenciais.",
        )


@pytest.mark.parametrize("field,value", [
    ("concept", 123),
    ("method", 123),
    ("inclusion_criteria", False),
    ("territorial_version", ""),
])
def test_metadata_rejects_non_text_or_blank_values(field, value):
    with pytest.raises(ValueError, match=field):
        metadata(**{field: value})


@pytest.mark.parametrize("country", ["b", "BRA", "br1", "áB", ""])
def test_metadata_rejects_invalid_country_code(country):
    with pytest.raises(ValueError, match="country_code"):
        metadata(country_code=country)


def test_metadata_normalizes_country_code_and_trims_text():
    item = metadata(country_code=" br ", concept=" hospital discharge count ")
    assert item.country_code == "BR"
    assert item.concept == "hospital discharge count"


def test_metadata_none_optional_fields_are_reported_as_missing_only_when_essential():
    item = metadata(method=None, inclusion_criteria=None)
    assert item.ausentes() == ()



def test_territorial_version_difference_requires_harmonization_transform():
    result = avaliar_comparabilidade(metadata(), metadata(territorial_version="official-2023"))
    assert result.status is StatusComparabilidade.COM_RESTRICOES
    assert result.required_transformations == ("harmonizacao_territorial",)
    with pytest.raises(ComparacaoBloqueada):
        exigir_comparabilidade(
            result, permitir_restricoes=True,
            justificativa="A revisão foi documentada, mas ainda não harmonizada.",
        )
    exigir_comparabilidade(
        result, permitir_restricoes=True,
        justificativa="Correspondência territorial oficial aplicada e validada.",
        transformacoes_aplicadas=("harmonizacao_territorial",),
    )


def test_cross_country_comparison_requires_contextual_harmonization():
    result = avaliar_comparabilidade(
        metadata(country_code="BR"),
        metadata(country_code="CL", source_id="DEIS-CL"),
    )
    with pytest.raises(ComparacaoBloqueada, match="revisao_contexto_nacional"):
        exigir_comparabilidade(
            result, permitir_restricoes=True,
            justificativa="Revisão nacional concluída.",
        )
    exigir_comparabilidade(
        result, permitir_restricoes=True,
        justificativa="Definições e cobertura nacional documentadas.",
        transformacoes_aplicadas=("revisao_contexto_nacional",),
    )


def test_age_standardization_difference_requires_standardization():
    result = avaliar_comparabilidade(
        metadata(), metadata(age_standardization="direct standardization, WHO 2000")
    )
    assert "padronizacao_etaria" in result.required_transformations
    with pytest.raises(ComparacaoBloqueada):
        exigir_comparabilidade(
            result, permitir_restricoes=True, justificativa="Revisão efetuada."
        )


def test_comparison_guard_rejects_string_for_applied_transformations():
    result = avaliar_comparabilidade(metadata(), metadata(territorial_version="2023"))
    with pytest.raises(TypeError):
        exigir_comparabilidade(
            result, permitir_restricoes=True, justificativa="review",
            transformacoes_aplicadas="harmonizacao_territorial",
        )


def test_sih_aihs_and_deis_hospital_discharges_are_not_directly_comparable():
    sih = metadata(event_unit="AIH", source_id="SIH/SUS", country_code="BR")
    deis = metadata(
        event_unit="egreso_hospitalario",
        source_id="DEIS-EGRESOS-HOSPITALARIOS",
        country_code="CL",
    )
    result = avaliar_comparabilidade(sih, deis)
    assert result.status is StatusComparabilidade.NAO_COMPARAVEL
    assert "DIFERENCA_EVENT_UNIT" in result.reason_codes


@pytest.mark.parametrize("field", ["method", "inclusion_criteria", "exclusion_criteria"])
def test_methodological_differences_require_registered_harmonization(field):
    result = avaliar_comparabilidade(
        metadata(), metadata(**{field: "different documented definition"})
    )
    assert result.status is StatusComparabilidade.COM_RESTRICOES
    assert "harmonizacao_metodologica" in result.required_transformations
    with pytest.raises(ComparacaoBloqueada, match="harmonizacao_metodologica"):
        exigir_comparabilidade(
            result, permitir_restricoes=True, justificativa="Revisão documentada."
        )
