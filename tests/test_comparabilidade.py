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
    exigir_comparabilidade(
        result, permitir_restricoes=True,
        justificativa="Definições nacionais revisadas e equivalência operacional documentada.",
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
