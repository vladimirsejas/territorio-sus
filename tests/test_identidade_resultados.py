from territorio_sus import ResultadoComparacao, Territorio


def test_same_text_code_in_different_countries_has_distinct_identity():
    br = Territorio("BR", "001", "Exemplo", "municipio", code_system="IBGE")
    cl = Territorio("CL", "001", "Ejemplo", "comuna", code_system="DEIS")
    assert br.identity_key != cl.identity_key


def test_territory_identity_preserves_leading_zero_and_version():
    item = Territorio("BR", "0035010", "Exemplo", "municipio",
                      territorial_version="2022", code_system="IBGE",
                      admin_level="municipal")
    assert item.identity_key == ("BR", "IBGE", "0035010", "2022")


def test_comparison_result_serializes_traceability():
    result = ResultadoComparacao(
        "cmp-1", ("indicator-a", "indicator-b"), ("BR:1", "CL:1"),
        ("2022",), {"status": "NAO_COMPARAVEL"}, ("src-a", "src-b"),
        ("transform-a",), "0.4.0", {}, ("event units differ",),
    )
    assert '"comparison_id": "cmp-1"' in result.to_json()


import pytest
from territorio_sus import validar_hierarquia


def test_hierarchy_requires_parent_in_same_country_and_version():
    parent = Territorio("CL", "CL-13", "Región Metropolitana", "region",
                        territorial_version="2024", code_system="DEIS")
    child = Territorio("CL", "13101", "Santiago", "comuna",
                       parent_territory_id="CL-13", territorial_version="2024",
                       code_system="DEIS")
    assert len(validar_hierarquia((parent, child))) == 2


def test_hierarchy_rejects_missing_parent():
    child = Territorio("CL", "13101", "Santiago", "comuna",
                       parent_territory_id="CL-13", territorial_version="2024",
                       code_system="DEIS")
    with pytest.raises(ValueError, match="não encontrado"):
        validar_hierarquia((child,))


def test_hierarchy_rejects_multi_node_cycle():
    a = Territorio("CL", "A", "A", "region", parent_territory_id="B",
                   territorial_version="2024", code_system="DEIS")
    b = Territorio("CL", "B", "B", "region", parent_territory_id="A",
                   territorial_version="2024", code_system="DEIS")
    with pytest.raises(ValueError, match="ciclo"):
        validar_hierarquia((a, b))


def test_hierarchy_rejects_non_territory_items():
    with pytest.raises(TypeError):
        validar_hierarquia(("not a territory",))
