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
