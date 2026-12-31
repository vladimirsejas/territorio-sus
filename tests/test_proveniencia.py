import pytest

from territorio_sus.proveniencia import FonteDados, Transformacao, para_json


def test_source_keeps_unknown_fields_as_none_and_serializes():
    source = FonteDados("deis-egresos", "CL", "DEIS", "Egresos hospitalarios")
    assert source.version is None
    assert '"country_code": "CL"' in para_json(source)


def test_source_rejects_invalid_retrieval_date():
    with pytest.raises(ValueError):
        FonteDados("x", "BR", "IBGE", "Censo", retrieval_date="31/12/2026")


def test_transformation_requires_input_source():
    with pytest.raises(ValueError):
        Transformacao("t1", (), "aggregate", {}, "out")


def test_transformation_records_warnings():
    item = Transformacao("t1", ("src",), "aggregate", {"by": "territory"}, "out",
                         warnings=("small-area suppression",))
    assert item.warnings == ("small-area suppression",)


def test_transformation_parameters_are_deeply_immutable_and_serializable():
    original = {"filters": {"years": [2020, 2021]}, "enabled": True}
    item = Transformacao("t2", ("src",), "filter", original, "out")
    original["filters"]["years"].append(2022)
    assert '"years": [2020, 2021]' in para_json(item)
    with pytest.raises(TypeError):
        item.parameters["new"] = "value"
    with pytest.raises(TypeError):
        item.parameters["filters"]["years"][0] = 1999


@pytest.mark.parametrize("parameters", [
    {"value": float("nan")},
    {"value": float("inf")},
    {1: "non-text key"},
    {"value": object()},
])
def test_transformation_rejects_non_json_or_non_finite_parameters(parameters):
    with pytest.raises(ValueError):
        Transformacao("t3", ("src",), "transform", parameters, "out")


def test_transformation_validates_sha256_output_hash():
    with pytest.raises(ValueError, match="SHA-256"):
        Transformacao("t4", ("src",), "transform", {}, "out", output_hash="not-a-hash")



def test_correspondence_provenance_validates_source_transformation_chain():
    from territorio_sus import (
        CorrespondenciaTerritorial, TipoRelacaoTerritorial, VinculoTerritorial,
        ProvenienciaCorrespondencia, validar_proveniencia_correspondencia,
    )
    correspondence = CorrespondenciaTerritorial(
        "crosswalk-2022", "BR", "BR", "IBGE", "IBGE", "2010", "2022",
        TipoRelacaoTerritorial.EQUIVALENCIA, "official_crosswalk", "IBGE",
        (VinculoTerritorial("A", "A"),),
    )
    source = FonteDados("ibge-crosswalk", "BR", "IBGE", "Malha e correspondência",
                        version="2022", url="https://example.org/crosswalk")
    transform = Transformacao(
        "build-crosswalk", ("ibge-crosswalk",), "build_crosswalk", {},
        "crosswalk-2022",
    )
    provenance = ProvenienciaCorrespondencia(
        "crosswalk-2022", "ibge-crosswalk", "build-crosswalk",
        "Documentação técnica da correspondência",
    )
    assert validar_proveniencia_correspondencia(
        correspondence, provenance, (source,), (transform,)
    ) is provenance


def test_correspondence_provenance_rejects_transformation_not_using_source():
    from territorio_sus import (
        CorrespondenciaTerritorial, TipoRelacaoTerritorial, VinculoTerritorial,
        ProvenienciaCorrespondencia, validar_proveniencia_correspondencia,
    )
    correspondence = CorrespondenciaTerritorial(
        "crosswalk-2022", "BR", "BR", "IBGE", "IBGE", "2010", "2022",
        TipoRelacaoTerritorial.EQUIVALENCIA, "official_crosswalk", "IBGE",
        (VinculoTerritorial("A", "A"),),
    )
    source = FonteDados("ibge-crosswalk", "BR", "IBGE", "Malha")
    other = FonteDados("other", "BR", "IBGE", "Outra fonte")
    transform = Transformacao("build", ("other",), "build_crosswalk", {}, "crosswalk-2022")
    provenance = ProvenienciaCorrespondencia("crosswalk-2022", "ibge-crosswalk", "build", "evidence")
    with pytest.raises(ValueError, match="não consome"):
        validar_proveniencia_correspondencia(
            correspondence, provenance, (source, other), (transform,)
        )


def test_correspondence_provenance_rejects_output_id_mismatch():
    from territorio_sus import (
        CorrespondenciaTerritorial, TipoRelacaoTerritorial, VinculoTerritorial,
        ProvenienciaCorrespondencia, validar_proveniencia_correspondencia,
    )
    correspondence = CorrespondenciaTerritorial(
        "crosswalk-2022", "BR", "BR", "IBGE", "IBGE", "2010", "2022",
        TipoRelacaoTerritorial.EQUIVALENCIA, "official_crosswalk", "IBGE",
        (VinculoTerritorial("A", "A"),),
    )
    source = FonteDados("ibge-crosswalk", "BR", "IBGE", "Malha")
    transform = Transformacao("build", ("ibge-crosswalk",), "build_crosswalk", {}, "other-output")
    provenance = ProvenienciaCorrespondencia("crosswalk-2022", "ibge-crosswalk", "build", "evidence")
    with pytest.raises(ValueError, match="saída da transformação"):
        validar_proveniencia_correspondencia(
            correspondence, provenance, (source,), (transform,)
        )
