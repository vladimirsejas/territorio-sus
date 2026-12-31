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
        "ANO_EGRESO": [2022, 2022],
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
        external_cause_diagnosis=None, sex="M", age_years=65,
    )
    assert rows[0].event_unit == "egreso_hospitalario"
    assert rows[0].territory_code_system == "DPA-CHL"
    assert not hasattr(rows[0], "service_commune_id")


def test_deis_adapter_filters_year_without_changing_event_unit():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101", "13102"],
        "ANO_EGRESO": [2021, 2022],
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
        assert "ANO_EGRESO" in str(error)
    else:
        raise AssertionError("A base sem ano deveria ser rejeitada.")


def test_deis_adapter_rejects_invalid_commune_code_and_year():
    bad_commune = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13A01"], "ANO_EGRESO": [2022],
    })
    bad_year = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101"], "ANO_EGRESO": [2022.5],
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
        AdaptadorDEISEgresos().adaptar([{"COMUNA_RESIDENCIA": "13101", "ANO_EGRESO": 2022}])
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
        "ANO_EGRESO": [2022],
        "MES_EGRESO": [7],
        "DIAG1": ["I10"],
        "DIAG2": ["E11"],
        "SEXO": ["F"],
        "EDAD_AÑOS": [54],
        "PERTENENCIA_ESTABLECIMIENTO_SALUD": ["Público"],
        "PREVISION": [1],
        "GLOSA_PREVISION": ["FONASA"],
        "GLOSA_PAIS_ORIGEN": ["Chileno"],
        "ETNIA": ["No se identifica con alguna etnia"],
        "GRUPO_EDAD": ["50 a 59"],
        "DIAS_ESTADA": [8],
        "CONDICION_EGRESO": ["1"],
        "GLOSA_INTERV_Q_PPAL": ["INTERVENCIÓN"],
        "GLOSA_PROCED_PPAL": ["PROCEDIMIENTO"],
    })
    row = AdaptadorDEISEgresos().adaptar(table)[0]
    assert row.residence_commune_name == "Santiago"
    assert row.residence_region_name == "Metropolitana de Santiago"
    assert row.provider_ownership == "Público"
    assert row.health_insurance_code == "1"
    assert row.health_insurance_name == "FONASA"
    assert row.origin_country == "Chileno"
    assert row.ethnicity == "No se identifica con alguna etnia"
    assert row.age_group == "50 a 59"
    assert row.length_of_stay_days == 8
    assert row.discharge_condition == "1"
    assert row.main_surgical_intervention == "INTERVENCIÓN"
    assert row.main_procedure == "PROCEDIMIENTO"
    assert row.discharge_month == 7


def test_deis_adapter_rejects_invalid_discharge_month():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101"],
        "ANO_EGRESO": [2022],
        "MES_EGRESO": [13],
    })
    try:
        AdaptadorDEISEgresos().adaptar(table)
    except ValueError as error:
        assert "MES_EGRESO" in str(error)
    else:
        raise AssertionError("Mês inválido deveria ser rejeitado.")

def test_deis_adapter_accepts_official_ascii_year_column_and_preserves_unknown_territory():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["*"],
        "REGION_RESIDENCIA": ["*"],
        "ANO_EGRESO": ["2022"],
        "GRUPO_EDAD": ["*"],
    })
    row = AdaptadorDEISEgresos().adaptar(table)[0]
    assert row.year == 2022
    assert row.residence_commune_id is None
    assert row.residence_region_id is None
    assert row.age_group is None
    assert row.discharge_month is None


def test_deis_adapter_rejects_ambiguous_year_columns():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101"],
        "ANO_EGRESO": ["2022"],
        "AÑO_EGRESO": ["2022"],
    })
    try:
        AdaptadorDEISEgresos().adaptar(table)
    except ValueError as error:
        assert "ambíguas" in str(error)
    else:
        raise AssertionError("Duas colunas de ano deveriam ser rejeitadas.")


def test_deis_adapter_rejects_wrong_dpa_code_lengths():
    bad_commune = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["1310"], "ANO_EGRESO": ["2022"],
    })
    bad_region = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101"], "REGION_RESIDENCIA": ["1"],
        "ANO_EGRESO": ["2022"],
    })
    for table in (bad_commune, bad_region):
        try:
            AdaptadorDEISEgresos().adaptar(table)
        except ValueError:
            pass
        else:
            raise AssertionError("Código territorial com comprimento incorreto deveria ser rejeitado.")

def test_deis_adapter_preserves_unknown_year_instead_of_inventing_archive_year():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["*"],
        "REGION_RESIDENCIA": ["*"],
        "ANO_EGRESO": ["*"],
    })
    row = AdaptadorDEISEgresos().adaptar(table)[0]
    assert row.year is None
    assert row.residence_commune_id is None
    assert row.residence_region_id is None


def test_deis_adapter_year_filter_excludes_records_without_observed_year():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101", "*"],
        "ANO_EGRESO": ["2022", "*"],
    })
    rows = AdaptadorDEISEgresos().adaptar(table, ano=2022)
    assert len(rows) == 1
    assert rows[0].year == 2022


def test_deis_adapter_converts_textual_asterisk_sentinels_to_none():
    table = pd.DataFrame({
        "COMUNA_RESIDENCIA": ["13101"],
        "ANO_EGRESO": ["2022"],
        "DIAG1": ["*"],
        "DIAG2": ["*"],
        "SEXO": ["*"],
        "GRUPO_EDAD": ["*"],
        "GLOSA_COMUNA_RESIDENCIA": ["*"],
        "GLOSA_REGION_RESIDENCIA": ["*"],
        "PERTENENCIA_ESTABLECIMIENTO_SALUD": ["*"],
        "PREVISION": ["*"],
        "GLOSA_PREVISION": ["*"],
        "GLOSA_PAIS_ORIGEN": ["*"],
        "ETNIA": ["*"],
        "CONDICION_EGRESO": ["*"],
        "GLOSA_INTERV_Q_PPAL": ["*"],
        "GLOSA_PROCED_PPAL": ["*"],
    })
    row = AdaptadorDEISEgresos().adaptar(table)[0]
    for field in (
        "diagnosis_primary", "external_cause_diagnosis", "sex", "age_group",
        "residence_commune_name", "residence_region_name", "provider_ownership",
        "health_insurance_code", "health_insurance_name", "origin_country",
        "ethnicity", "discharge_condition", "main_surgical_intervention",
        "main_procedure",
    ):
        assert getattr(row, field) is None
