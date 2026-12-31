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



def test_indicador_trata_limitacao_string_como_um_item():
    indicador = Indicador(
        "indicador_teste", "BR", "350010", "2025", 1, "unidade",
        "fonte", "1.0", limitations="cobertura parcial",
    )
    assert indicador.limitations == ("cobertura parcial",)


@pytest.mark.parametrize("data", ["2025-1-01", "2025-01-1", "20250101", "2025-W01-1"])
def test_territorio_rejeita_data_fora_do_formato_iso_exigido(data):
    with pytest.raises(ValueError, match="AAAA-MM-DD"):
        Territorio("BR", "1", "Território", "municipio", valid_from=data)


def test_adaptador_funciona_com_indices_duplicados():
    tabela = pd.DataFrame(
        {
            "MUNIC_RES": ["350010", "350020"],
            "MUNIC_MOV": ["350030", "350040"],
            "internacoes": [7, 4],
        },
        index=[5, 5],
    )
    fluxos = adaptar_fluxos_sih(tabela, 2025)
    assert [fluxo.count for fluxo in fluxos] == [7, 4]
    assert [fluxo.residence_territory_id for fluxo in fluxos] == ["350010", "350020"]



@pytest.mark.parametrize("periodo", ["0000", "0000-01", "2025-00", "2025-13"])
def test_contrato_rejeita_periodo_invalido(periodo):
    with pytest.raises(ValueError, match="period"):
        Fluxo("BR", "a", "b", periodo, "evento", "registro", 1, "fonte")


def test_comparabilidade_trata_dimensao_string_como_um_item():
    avaliacao = AvaliacaoComparabilidade(
        "COMPARABLE", "Definições e cobertura equivalentes.", "território"
    )
    assert avaliacao.dimensions_checked == ("território",)



def test_adaptador_normaliza_codigos_municipais_numericos():
    tabela = pd.DataFrame(
        {
            "MUNIC_RES": [350010.0, 3500205.0],
            "MUNIC_MOV": [350030.0, 3500405.0],
            "internacoes": [2, 3],
        }
    )
    fluxos = adaptar_fluxos_sih(tabela, 2025)
    assert [fluxo.residence_territory_id for fluxo in fluxos] == ["350010", "350020"]
    assert [fluxo.service_territory_id for fluxo in fluxos] == ["350030", "350040"]


@pytest.mark.parametrize("codigo", ["abc", "123", "35001000", None])
def test_adaptador_rejeita_codigo_municipal_invalido(codigo):
    tabela = pd.DataFrame(
        {"MUNIC_RES": [codigo], "MUNIC_MOV": ["350030"], "internacoes": [1]}
    )
    with pytest.raises(ValueError, match="MUNIC_RES"):
        adaptar_fluxos_sih(tabela, 2025)
