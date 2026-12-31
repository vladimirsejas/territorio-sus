import pandas as pd

from territorio_sus import (
    AdaptadorNacional, AdaptadorSIH, AdaptadorDEISEgresos,
    EgresoHospitalario, adaptar_fluxos_sih,
)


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



def test_deis_adapter_implements_national_interface_without_faking_service_flow():
    adapter = AdaptadorDEISEgresos()
    assert isinstance(adapter, AdaptadorNacional)
    assert adapter.country_code == "CL"
    assert adapter.source_id == "DEIS-EGRESOS-HOSPITALARIOS"
    assert adapter.event_unit == "egreso_hospitalario"
    assert adapter.code_system == "DPA-CHL"


def test_deis_adapter_preserves_residence_commune_and_official_fields():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": [13101, 13102],
        "REGION_RESIDENCIA": [13, 13],
        "AÑO_EGRESO": [2022, 2022],
        "DIAG1": ["I10", "J18"],
        "DIAG2": ["", "E11"],
        "SEXO": ["M", "F"],
        "EDAD_AÑOS": [65, 42],
    })
    rows = AdaptadorDEISEgresos().adaptar(table)
    assert len(rows) == 2
    assert rows[0] == EgresoHospitalario(
        country_code="CL", residence_commune_id="13101",
        residence_region_id="13", year=2022, diagnosis_primary="I10",
        diagnosis_secondary=None, sex="M", age_years=65,
    )
    assert rows[0].event_unit == "egreso_hospitalario"
    assert rows[0].territory_code_system == "DPA-CHL"
    assert not hasattr(rows[0], "service_commune_id")


def test_deis_adapter_filters_year_without_changing_event_unit():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101", "13102"],
        "AÑO_EGRESO": [2021, 2022],
    })
    rows = AdaptadorDEISEgresos().adaptar(table, ano=2022)
    assert len(rows) == 1
    assert rows[0].residence_commune_id == "13102"
    assert rows[0].year == 2022


def test_deis_adapter_rejects_missing_required_columns():
    table = pd.DataFrame({"COMUNA_RESIDENCIA": ["13101"]})
    try:
        AdaptadorDEISEgresos().adaptar(table)
    except ValueError as error:
        assert "AÑO_EGRESO" in str(error)
    else:
        raise AssertionError("A base sem ano deveria ser rejeitada.")


def test_deis_adapter_rejects_invalid_commune_code_and_year():
    bad_commune = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13A01"], "AÑO_EGRESO": [2022],
    })
    bad_year = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101"], "AÑO_EGRESO": [2022.5],
    })
    for table in (bad_commune, bad_year):
        try:
            AdaptadorDEISEgresos().adaptar(table)
        except ValueError:
            pass
        else:
            raise AssertionError("A base inválida deveria ser rejeitada.")


def test_deis_adapter_rejects_non_dataframe_input():
    try:
        AdaptadorDEISEgresos().adaptar([{"COMUNA_RESIDENCIA": "13101", "AÑO_EGRESO": 2022}])
    except TypeError:
        pass
    else:
        raise AssertionError("Entrada que não é DataFrame deveria ser rejeitada.")



def test_deis_adapter_preserves_extended_official_columns():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101"],
        "GLOSA_COMUNA_RESIDENCIA": ["Santiago"],
        "REGION_RESIDENCIA": ["13"],
        "GLOSA_REGION_RESIDENCIA": ["Metropolitana de Santiago"],
        "AÑO_EGRESO": [2022],
        "MES_EGRESO": [7],
        "DIAG1": ["I10"],
        "DIAG2": ["E11"],
        "SEXO": ["F"],
        "EDAD_AÑOS": [54],
        "PERTENENCIA_ESTABLECIMIENTO_SALUD": ["Público"],
        "PREVISION": [1],
        "GLOSA_PREVISION": ["FONASA"],
        "GLOSA_PAIS_ORIGEN": ["Chile"],
        "ETNIA": ["No informa"],
    })
    row = AdaptadorDEISEgresos().adaptar(table)[0]
    assert row.residence_commune_name == "Santiago"
    assert row.residence_region_name == "Metropolitana de Santiago"
    assert row.provider_ownership == "Público"
    assert row.health_insurance_code == "1"
    assert row.health_insurance_name == "FONASA"
    assert row.origin_country == "Chile"
    assert row.ethnicity == "No informa"
    assert row.discharge_month == 7


def test_deis_adapter_rejects_invalid_discharge_month():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101"],
        "AÑO_EGRESO": [2022],
        "MES_EGRESO": [13],
    })
    try:
        AdaptadorDEISEgresos().adaptar(table)
    except ValueError as error:
        assert "MES_EGRESO" in str(error)
    else:
        raise AssertionError("Mês inválido deveria ser rejeitado.")
