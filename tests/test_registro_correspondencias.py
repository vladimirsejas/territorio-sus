import json

import pytest

from territorio_sus import (
    CorrespondenciaTerritorial,
    RegistroCorrespondencias,
    TipoRelacaoTerritorial,
    VinculoTerritorial,
)


def correspondence(identifier="ibge-2010-2022"):
    return CorrespondenciaTerritorial(
        correspondence_id=identifier,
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


def test_registry_add_is_immutable_and_lookup_uses_exact_id():
    first = RegistroCorrespondencias()
    second = first.adicionar(correspondence())
    assert first.listar() == ()
    assert second.obter("ibge-2010-2022") == correspondence()
    assert len(second.listar()) == 1


def test_registry_rejects_duplicate_ids_on_add_and_construction():
    item = correspondence()
    with pytest.raises(ValueError, match="já registrada"):
        RegistroCorrespondencias((item,)).adicionar(item)
    with pytest.raises(ValueError, match="duplicado"):
        RegistroCorrespondencias((item, item))


def test_registry_rejects_non_correspondence_items():
    with pytest.raises(TypeError, match="apenas CorrespondenciaTerritorial"):
        RegistroCorrespondencias(("not a correspondence",))


def test_registry_lookup_missing_id_raises_key_error():
    with pytest.raises(KeyError):
        RegistroCorrespondencias().obter("missing")


def test_registry_json_round_trip_preserves_relationship_and_links():
    item = CorrespondenciaTerritorial(
        correspondence_id="municipal-aggregation",
        source_country_code="BR",
        target_country_code="BR",
        source_code_system="IBGE",
        target_code_system="IBGE",
        source_territorial_version="2010",
        target_territorial_version="2022",
        relationship=TipoRelacaoTerritorial.AGREGACAO,
        method="population_weighted_crosswalk",
        source="IBGE",
        links=(
            VinculoTerritorial("A", "X", 0.4),
            VinculoTerritorial("B", "X", 0.6),
        ),
        weight_basis="resident_population_2022",
        evidence="Technical documentation",
    )
    original = RegistroCorrespondencias((item,))
    restored = RegistroCorrespondencias.de_json(original.para_json())
    assert restored == original
    assert restored.obter("municipal-aggregation").links[1].weight == 0.6


def test_registry_serialization_is_deterministic():
    registry = RegistroCorrespondencias((correspondence(),))
    assert registry.para_json() == registry.para_json()


@pytest.mark.parametrize("version", [2, True, "1", 1.0, None])
def test_registry_rejects_unsupported_or_wrongly_typed_schema_version(version):
    payload = {"schema_version": version, "correspondences": []}
    with pytest.raises(ValueError, match="não suportada"):
        RegistroCorrespondencias.de_dict(payload)


@pytest.mark.parametrize("payload", [
    [],
    {"schema_version": 1},
    {"schema_version": 1, "correspondences": [], "extra": True},
    {"schema_version": 1, "correspondences": {}},
])
def test_registry_rejects_invalid_top_level_structure(payload):
    with pytest.raises(ValueError):
        RegistroCorrespondencias.de_dict(payload)


def test_registry_rejects_unknown_or_missing_correspondence_fields():
    payload = json.loads(RegistroCorrespondencias((correspondence(),)).para_json())
    payload["correspondences"][0]["unexpected"] = "value"
    with pytest.raises(ValueError, match="campos ausentes ou desconhecidos"):
        RegistroCorrespondencias.de_dict(payload)


def test_registry_rejects_invalid_json():
    with pytest.raises(ValueError, match="JSON"):
        RegistroCorrespondencias.de_json("{invalid")
