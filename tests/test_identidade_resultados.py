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



from territorio_sus import FonteDados, Transformacao, criar_resultado_comparacao
from territorio_sus.comparabilidade import ComparacaoBloqueada


def _comparison_metadata(country="BR", source="source-br", event_unit="hospital discharge"):
    return dict(
        country_code=country, concept="hospital discharge count",
        numerator_definition="completed discharges",
        denominator_definition="not applicable", unit="count",
        event_unit=event_unit, period="2022", age_group="all ages",
        population_coverage="all residents", geographic_coverage="national",
        classification_system="ICD-10", classification_version="2019",
        source_id=source, method="administrative record",
        inclusion_criteria="completed", exclusion_criteria="none",
        age_standardization="not applicable", rate_type="not a rate",
        territorial_version="2022",
    )


def test_comparison_factory_records_sources_and_transformations():
    a = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    b = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Hospital discharges")
    transform = Transformacao("transform-1", ("source-br",), "aggregate", {}, "out-1")
    result = criar_resultado_comparacao(
        comparison_id="cmp-2", metadados_a=a, metadados_b=b,
        indicator_refs=("ind-a", "ind-b"), territory_refs=("BR:1",),
        periods=("2022",), fontes=(source,), transformacoes=(transform,),
        software_version="0.4.0", result={"difference": 0.0},
    )
    assert result.source_refs == ("source-br",)
    assert result.transformation_refs == ("transform-1",)
    assert result.comparability["status"] == "COMPARAVEL"


def test_comparison_factory_requires_all_metadata_sources():
    a = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    b = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    with pytest.raises(ValueError, match="fontes citadas"):
        criar_resultado_comparacao(
            comparison_id="cmp-3", metadados_a=a, metadados_b=b,
            indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(), software_version="0.4.0", result={},
        )


def test_comparison_factory_rejects_source_country_mismatch():
    a = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    b = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "CL", "Ministry", "Dataset")
    with pytest.raises(ValueError, match="país da fonte"):
        criar_resultado_comparacao(
            comparison_id="cmp-4", metadados_a=a, metadados_b=b,
            indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(source,), software_version="0.4.0", result={},
        )


def test_comparison_factory_blocks_country_difference_without_justification():
    a = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    b = __import__("territorio_sus").MetadadosIndicador(
        **_comparison_metadata(country="CL", source="source-cl")
    )
    sources = (
        FonteDados("source-br", "BR", "Ministry BR", "Dataset BR"),
        FonteDados("source-cl", "CL", "Ministry CL", "Dataset CL"),
    )
    with pytest.raises(ComparacaoBloqueada):
        criar_resultado_comparacao(
            comparison_id="cmp-5", metadados_a=a, metadados_b=b,
            indicator_refs=("a", "b"), territory_refs=("BR:1", "CL:1"),
            periods=("2022",), fontes=sources, software_version="0.4.0", result={},
        )


def test_comparison_factory_records_authorized_cross_country_restriction():
    a = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    b = __import__("territorio_sus").MetadadosIndicador(
        **_comparison_metadata(country="CL", source="source-cl")
    )
    sources = (
        FonteDados("source-br", "BR", "Ministry BR", "Dataset BR"),
        FonteDados("source-cl", "CL", "Ministry CL", "Dataset CL"),
    )
    with pytest.raises(ComparacaoBloqueada, match="revisao_contexto_nacional"):
        criar_resultado_comparacao(
            comparison_id="cmp-6-blocked", metadados_a=a, metadados_b=b,
            indicator_refs=("a", "b"), territory_refs=("BR:1", "CL:1"),
            periods=("2022",), fontes=sources, software_version="0.4.0", result={},
            permitir_restricoes=True,
            justificativa="Equivalência operacional revisada e documentada.",
        )
    transform = Transformacao(
        "review-national-context", ("source-br", "source-cl"),
        "revisao_contexto_nacional", {}, "harmonized-context",
    )
    result = criar_resultado_comparacao(
        comparison_id="cmp-6", metadados_a=a, metadados_b=b,
        indicator_refs=("a", "b"), territory_refs=("BR:1", "CL:1"),
        periods=("2022",), fontes=sources, transformacoes=(transform,),
        software_version="0.4.0", result={},
        permitir_restricoes=True,
        justificativa="Equivalência operacional revisada e documentada.",
    )
    assert result.comparability["status"] == "COM_RESTRICOES"
    assert "Equivalência operacional revisada e documentada." in result.limitations


def test_comparison_factory_blocks_missing_metadata_before_source_lookup():
    territorio_sus = __import__("territorio_sus")
    metadata = territorio_sus.MetadadosIndicador(
        **_comparison_metadata(source=None)
    )
    assessment = territorio_sus.avaliar_comparabilidade(metadata, metadata)
    assert assessment.status is territorio_sus.StatusComparabilidade.NAO_COMPARAVEL
    assert assessment.reason_codes == ("METADADOS_ESSENCIAIS_AUSENTES",)
    with pytest.raises(ComparacaoBloqueada, match="NAO_COMPARAVEL.*METADADOS_ESSENCIAIS_AUSENTES"):
        criar_resultado_comparacao(
            comparison_id="cmp-missing", metadados_a=metadata, metadados_b=metadata,
            indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(), software_version="0.4.0", result={},
        )


def test_comparison_factory_rejects_transformation_with_unknown_input():
    a = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    transform = Transformacao("transform-unknown", ("not-registered",), "aggregate", {}, "out")
    with pytest.raises(ValueError, match="entradas ainda não registradas"):
        criar_resultado_comparacao(
            comparison_id="cmp-lineage", metadados_a=a, metadados_b=a,
            indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(source,), transformacoes=(transform,),
            software_version="0.4.0", result={},
        )


def test_comparison_factory_accepts_ordered_transformation_chain():
    a = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    first = Transformacao("transform-1", ("source-br",), "clean", {}, "cleaned")
    second = Transformacao("transform-2", ("cleaned",), "aggregate", {}, "aggregated")
    result = criar_resultado_comparacao(
        comparison_id="cmp-chain", metadados_a=a, metadados_b=a,
        indicator_refs=("a", "b"), territory_refs=("BR:1",),
        periods=("2022",), fontes=(source,), transformacoes=(first, second),
        software_version="0.4.0", result={},
    )
    assert result.transformation_refs == ("transform-1", "transform-2")


def test_comparison_factory_rejects_duplicate_source_ids():
    a = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    duplicate = FonteDados("source-br", "BR", "Other ministry", "Other dataset")
    with pytest.raises(ValueError, match="source_id duplicado"):
        criar_resultado_comparacao(
            comparison_id="cmp-duplicate", metadados_a=a, metadados_b=a,
            indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(source, duplicate),
            software_version="0.4.0", result={},
        )


def test_comparison_result_nested_data_is_immutable_and_json_safe():
    comparability = {"status": "COMPARAVEL", "details": {"checked": ["unit", "period"]}}
    values = {"difference": 0.0, "diagnostics": {"n": 10}}
    result = ResultadoComparacao(
        "cmp-immutable", ("a", "b"), ("BR:1",), ("2022",),
        comparability, ("src",), (), "0.4.0", values, (),
    )
    values["diagnostics"]["n"] = 99
    assert '"n": 10' in result.to_json()
    with pytest.raises(TypeError):
        result.result["new"] = "value"
    with pytest.raises(TypeError):
        result.result["diagnostics"]["n"] = 20
    exported = result.to_dict()
    exported["diagnostics"] = "external mutation"
    assert result.result["diagnostics"]["n"] == 10


def test_comparison_result_rejects_non_finite_numbers():
    with pytest.raises(ValueError, match="NaN ou infinito"):
        ResultadoComparacao(
            "cmp-nan", ("a", "b"), ("BR:1",), ("2022",),
            {"status": "COMPARAVEL"}, ("src",), (), "0.4.0",
            {"value": float("nan")}, (),
        )


def test_comparison_result_rejects_string_instead_of_reference_sequence():
    with pytest.raises(ValueError, match="sequência de textos"):
        ResultadoComparacao(
            "cmp-string", "indicator-a", ("BR:1",), ("2022",),
            {"status": "COMPARAVEL"}, ("src",), (), "0.4.0", {}, (),
        )


def test_hierarchy_rejects_duplicate_contextual_identity():
    first = Territorio("BR", "350010", "Município", "municipio",
                       territorial_version="2022", code_system="IBGE")
    duplicate = Territorio("BR", "350010", "Nome divergente", "municipio",
                           territorial_version="2022", code_system="IBGE")
    with pytest.raises(ValueError, match="identidades territoriais duplicadas"):
        validar_hierarquia((first, duplicate))


def test_hierarchy_rejects_self_parent():
    item = Territorio("BR", "350010", "Município", "municipio",
                      parent_territory_id="350010",
                      territorial_version="2022", code_system="IBGE")
    with pytest.raises(ValueError, match="pai de si próprio"):
        validar_hierarquia((item,))


def test_hierarchy_rejects_parent_from_different_code_system():
    parent = Territorio("BR", "35", "São Paulo", "uf",
                        territorial_version="2022", code_system="CODIGO-A")
    child = Territorio("BR", "350010", "Município", "municipio",
                       parent_territory_id="35",
                       territorial_version="2022", code_system="CODIGO-B")
    with pytest.raises(ValueError, match="mesmo país, sistema de códigos e versão"):
        validar_hierarquia((parent, child))


def test_comparison_factory_rejects_duplicate_transformation_ids():
    metadata = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    first = Transformacao("same-id", ("source-br",), "clean", {}, "cleaned-a")
    second = Transformacao("same-id", ("cleaned-a",), "aggregate", {}, "aggregated")
    with pytest.raises(ValueError, match="transformation_id duplicado"):
        criar_resultado_comparacao(
            comparison_id="cmp-duplicate-transform", metadados_a=metadata,
            metadados_b=metadata, indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(source,), transformacoes=(first, second),
            software_version="0.4.0", result={},
        )


def test_comparison_factory_rejects_transformation_output_colliding_with_source():
    metadata = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    transform = Transformacao("transform-collision", ("source-br",), "clean", {}, "source-br")
    with pytest.raises(ValueError, match="output_id duplicado ou em conflito"):
        criar_resultado_comparacao(
            comparison_id="cmp-output-collision", metadados_a=metadata,
            metadados_b=metadata, indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(source,), transformacoes=(transform,),
            software_version="0.4.0", result={},
        )


def test_comparison_factory_rejects_forward_transformation_reference():
    metadata = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    first = Transformacao("transform-first", ("later-output",), "aggregate", {}, "first-output")
    later = Transformacao("transform-later", ("source-br",), "clean", {}, "later-output")
    with pytest.raises(ValueError, match="entradas ainda não registradas"):
        criar_resultado_comparacao(
            comparison_id="cmp-forward-reference", metadados_a=metadata,
            metadados_b=metadata, indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(source,), transformacoes=(first, later),
            software_version="0.4.0", result={},
        )



def test_comparison_factory_requires_territorial_harmonization_transformation():
    metadata_type = __import__("territorio_sus").MetadadosIndicador
    a = metadata_type(**_comparison_metadata())
    b = metadata_type(**_comparison_metadata())
    b = __import__("dataclasses").replace(b, territorial_version="2023")
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    with pytest.raises(ComparacaoBloqueada, match="harmonizacao_territorial"):
        criar_resultado_comparacao(
            comparison_id="cmp-territory-blocked", metadados_a=a, metadados_b=b,
            indicator_refs=("a", "b"), territory_refs=("BR:1",), periods=("2022",),
            fontes=(source,), software_version="0.4.0", result={},
            permitir_restricoes=True, justificativa="Revisão documentada.",
        )
    transform = Transformacao(
        "territorial-harmonization", ("source-br",),
        "harmonizacao_territorial", {}, "harmonized-territory",
    )
    result = criar_resultado_comparacao(
        comparison_id="cmp-territory-ok", metadados_a=a, metadados_b=b,
        indicator_refs=("a", "b"), territory_refs=("BR:1",), periods=("2022",),
        fontes=(source,), transformacoes=(transform,),
        software_version="0.4.0", result={},
        permitir_restricoes=True, justificativa="Correspondência territorial aplicada.",
    )
    assert result.comparability["status"] == "COM_RESTRICOES"
    assert result.transformation_refs == ("territorial-harmonization",)


def test_comparison_factory_rejects_periods_inconsistent_with_metadata():
    metadata = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    with pytest.raises(ValueError, match="períodos dos metadados"):
        criar_resultado_comparacao(
            comparison_id="cmp-period-mismatch", metadados_a=metadata,
            metadados_b=metadata, indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2023",), fontes=(source,),
            software_version="0.4.0", result={},
        )


def test_comparison_factory_rejects_incoherent_indicator_references():
    metadata = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    with pytest.raises(ValueError, match="dois indicadores distintos"):
        criar_resultado_comparacao(
            comparison_id="cmp-indicator-refs", metadados_a=metadata,
            metadados_b=metadata, indicator_refs=("same", "same"),
            territory_refs=("BR:1",), periods=("2022",), fontes=(source,),
            software_version="0.4.0", result={},
        )


def test_territorial_harmonization_must_consume_compared_indicator_source():
    metadata = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    other = FonteDados("other-source", "BR", "Other", "Dataset")
    transform = Transformacao(
        "harmonize-unrelated", ("other-source",),
        "harmonizacao_territorial", {}, "harmonized",
    )
    with pytest.raises(ValueError, match="fonte de pelo menos um"):
        criar_resultado_comparacao(
            comparison_id="cmp-unrelated-harmonization", metadados_a=metadata,
            metadados_b=metadata, indicator_refs=("a", "b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(source, other), transformacoes=(transform,),
            software_version="0.4.0", result={},
        )


def test_comparison_evaluation_contains_the_two_indicator_references():
    metadata = __import__("territorio_sus").MetadadosIndicador(**_comparison_metadata())
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")
    result = criar_resultado_comparacao(
        comparison_id="cmp-refs", metadados_a=metadata, metadados_b=metadata,
        indicator_refs=("indicator-left", "indicator-right"),
        territory_refs=("BR:1",), periods=("2022",), fontes=(source,),
        software_version="0.4.0", result={},
    )
    assert result.comparability["indicator_refs"] == ("indicator-left", "indicator-right")

def test_methodological_harmonization_requires_and_accepts_registered_transform():
    metadata_type = __import__("territorio_sus").MetadadosIndicador
    a = metadata_type(**_comparison_metadata())
    b = __import__("dataclasses").replace(a, method="different documented method")
    source = FonteDados("source-br", "BR", "Ministry", "Dataset")

    with pytest.raises(ComparacaoBloqueada, match="harmonizacao_metodologica"):
        criar_resultado_comparacao(
            comparison_id="cmp-method-blocked", metadados_a=a, metadados_b=b,
            indicator_refs=("method-a", "method-b"), territory_refs=("BR:1",),
            periods=("2022",), fontes=(source,), software_version="0.4.0", result={},
            permitir_restricoes=True, justificativa="Método revisado.",
        )

    transform = Transformacao(
        "method-harmonization", ("source-br",),
        "harmonizacao_metodologica", {}, "method-harmonized",
    )
    result = criar_resultado_comparacao(
        comparison_id="cmp-method-ok", metadados_a=a, metadados_b=b,
        indicator_refs=("method-a", "method-b"), territory_refs=("BR:1",),
        periods=("2022",), fontes=(source,), transformacoes=(transform,),
        software_version="0.4.0", result={},
        permitir_restricoes=True, justificativa="Método harmonizado e documentado.",
    )
    assert result.comparability["status"] == "COM_RESTRICOES"
    assert result.transformation_refs == ("method-harmonization",)
