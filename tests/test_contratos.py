import pandas as pd
import pytest

from territorio_sus import (
    AvaliacaoComparabilidade,
    Fluxo,
    Indicador,
    Territorio,
    adaptar_fluxos_sih,
)


def test_territorio_aceita_identificador_nao_ibge():
    territorio = Territorio(
        country_code="CL",
        territory_id="CL-13101",
        territory_name="Santiago",
        territory_type="comuna",
        parent_territory_id="CL-RM",
        territorial_version="DEIS-2024",
        source="DEIS",
    )
    assert territorio.country_code == "CL"
    assert territorio.territory_id == "CL-13101"


def test_territorio_preserva_zero_a_esquerda():
    territorio = Territorio("BR", "0035010", "Município teste", "municipio")
    assert territorio.territory_id == "0035010"


@pytest.mark.parametrize("codigo", ["", "BRA", "1", "br1"])
def test_territorio_rejeita_codigo_de_pais_invalido(codigo):
    with pytest.raises(ValueError):
        Territorio(codigo, "x-1", "Território", "municipio")


def test_territorio_rejeita_intervalo_temporal_invertido():
    with pytest.raises(ValueError):
        Territorio(
            "BR", "1", "Território", "municipio",
            valid_from="2025-01-01", valid_to="2024-12-31",
        )


def test_fluxo_registra_unidade_de_evento_sem_assumir_pessoa():
    fluxo = Fluxo(
        "BR", "350010", "350030", "2025", "internacao", "AIH", 12,
        "SIH/SUS", "regioes_saude.csv",
    )
    assert fluxo.event_unit == "AIH"
    assert fluxo.count == 12


@pytest.mark.parametrize("quantidade", [-1, 1.5, True])
def test_fluxo_rejeita_contagem_invalida(quantidade):
    with pytest.raises(ValueError):
        Fluxo("BR", "a", "b", "2025", "evento", "registro", quantidade, "fonte")


def test_indicador_preserva_valor_ausente_e_limitacoes():
    indicador = Indicador(
        "leitos_sus_por_mil", "BR", "SP", "2025", None, "leitos/1000 hab.",
        "CNES", "1.0", limitations=("cadastro não comprova disponibilidade",),
    )
    assert indicador.value is None
    assert indicador.limitations == ("cadastro não comprova disponibilidade",)


def test_comparabilidade_nao_avaliada_nao_e_comparavel():
    avaliacao = AvaliacaoComparabilidade("NOT_ASSESSED", "Cobertura ainda não examinada.")
    assert avaliacao.status != "COMPARABLE"


def test_adaptador_converte_agregados_sih_para_contrato_comum():
    tabela = pd.DataFrame({
        "MUNIC_RES": ["350010", "350010"],
        "MUNIC_MOV": ["350010", "350030"],
        "internacoes": [8, 3],
    })
    fluxos = adaptar_fluxos_sih(tabela, 2025)
    assert len(fluxos) == 2
    assert fluxos[1].residence_territory_id == "350010"
    assert fluxos[1].service_territory_id == "350030"
    assert fluxos[1].count == 3
    assert fluxos[1].event_unit == "AIH"


def test_adaptador_rejeita_colunas_ausentes():
    with pytest.raises(ValueError, match="MUNIC_MOV"):
        adaptar_fluxos_sih(pd.DataFrame({"MUNIC_RES": ["350010"]}), 2025)
