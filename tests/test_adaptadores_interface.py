import pandas as pd

from territorio_sus import AdaptadorNacional, AdaptadorSIH, adaptar_fluxos_sih


def test_sih_adapter_implements_minimal_national_interface():
    adapter = AdaptadorSIH()
    assert isinstance(adapter, AdaptadorNacional)
    assert adapter.country_code == "BR"
    assert adapter.source_id == "SIH/SUS"
    assert adapter.event_unit == "AIH"
    assert adapter.code_system == "IBGE"


def test_sih_adapter_delegates_to_legacy_public_function():
    table = pd.DataFrame({
        "MUNIC_RES": ["350950"],
        "MUNIC_MOV": ["350950"],
        "internacoes": [3],
    })
    adapter_result = AdaptadorSIH().adaptar(table, ano=2024)
    legacy_result = adaptar_fluxos_sih(table, ano=2024)
    assert adapter_result == legacy_result
    assert adapter_result[0].event_unit == "AIH"


def test_sih_adapter_rejects_invalid_national_input():
    table = pd.DataFrame({"MUNIC_RES": ["350950"]})
    try:
        AdaptadorSIH().adaptar(table, ano=2024)
    except ValueError as error:
        assert "MUNIC_MOV" in str(error)
    else:
        raise AssertionError("Entrada inválida deveria ser rejeitada.")
