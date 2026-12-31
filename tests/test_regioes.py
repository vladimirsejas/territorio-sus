import math

import pandas as pd
import pytest

from territorio_sus import avaliar_regioes

MAPA = pd.DataFrame(
    {"municipio": ["350010", "350020", "350030"], "regiao": ["A", "A", "B"]}
)


def tabela(*pares):
    return pd.DataFrame(pares, columns=["MUNIC_RES", "MUNIC_MOV"])


def linha(resultado, regiao):
    return resultado.regioes.set_index("regiao").loc[regiao]


def test_contas_basicas():
    r = avaliar_regioes(
        tabela(
            ("350010", "350010"),  # mora em A, internado em A
            ("350010", "350020"),  # mora em A, outra cidade de A
            ("350020", "350030"),  # mora em A, internado em B
            ("350030", "350030"),  # mora em B, internado em B
        ),
        MAPA,
    )
    a, b = linha(r, "A"), linha(r, "B")
    assert (a.internacoes_residentes, a.atendidas_dentro, a.atendidas_fora) == (3, 2, 1)
    assert a.pct_dentro == pytest.approx(200 / 3)
    assert a.pct_evasao == pytest.approx(100 / 3)
    assert a.pct_invasao == 0
    assert (b.atendimentos_na_regiao, b.de_fora, b.pct_invasao) == (2, 1, 50)
    assert r.resumo["pct_dentro_geral"] == 75
    assert r.resumo["total"] == r.resumo["usados"] == 4


def test_fronteiras_do_mapa_e_codigos_ruins():
    r = avaliar_regioes(
        tabela(
            ("330455", "350010"),  # de outro estado, atendido em A
            ("350010", "330455"),  # de A, atendido em outro estado
            ("330455", "330455"),  # nada a ver com o mapa
            (None, "350010"),
            ("abc", "350010"),
        ),
        MAPA,
    )
    a = linha(r, "A")
    assert (a.internacoes_residentes, a.pct_evasao) == (1, 100)
    assert (a.de_fora, a.pct_invasao) == (1, 100)
    assert r.resumo["total"] == 5
    assert r.resumo["usados"] == 2
    assert r.resumo["fora_codigo_invalido"] == 2
    assert r.resumo["fora_moradia_e_atendimento_fora_do_mapa"] == 1
    assert math.isnan(linha(r, "B").pct_dentro)


def test_codigo_com_7_digitos_e_numero():
    r = avaliar_regioes(tabela((3500105, 350010.0)), MAPA)
    assert linha(r, "A").atendidas_dentro == 1


def test_tabela_somada():
    dados = tabela(("350010", "350010"), ("350010", "350030"))
    dados["qtd"] = [90, 10]
    r = avaliar_regioes(dados, MAPA, coluna_contagem="qtd")
    assert linha(r, "A").pct_evasao == 10
    assert any("B" in aviso for aviso in r.avisos)


def test_contagem_invalida():
    dados = tabela(("350010", "350010"))
    dados["qtd"] = [-1]
    with pytest.raises(ValueError):
        avaliar_regioes(dados, MAPA, coluna_contagem="qtd")


def test_municipio_em_duas_regioes():
    mapa = pd.DataFrame({"municipio": ["350010", "350010"], "regiao": ["A", "B"]})
    with pytest.raises(ValueError):
        avaliar_regioes(tabela(("350010", "350010")), mapa)


def test_tabela_vazia():
    r = avaliar_regioes(tabela(), MAPA)
    assert r.resumo["total"] == 0
    assert r.resumo["pct_dentro_geral"] is None



def test_indices_duplicados_nao_desalinham_residencia_atendimento_e_contagem():
    dados = pd.DataFrame(
        {
            "MUNIC_RES": ["350010", "350020", "350030"],
            "MUNIC_MOV": ["350010", "350030", "350030"],
            "qtd": [10, 20, 30],
        },
        index=[4, 4, 9],
    )
    r = avaliar_regioes(dados, MAPA, coluna_contagem="qtd")
    a, b = linha(r, "A"), linha(r, "B")
    assert a.internacoes_residentes == 30
    assert a.atendidas_dentro == 10
    assert a.atendidas_fora == 20
    assert b.internacoes_residentes == 30
    assert b.atendidas_dentro == 30


def test_colunas_obrigatorias_ausentes_geram_erro_claro():
    with pytest.raises(ValueError, match="MUNIC_MOV"):
        avaliar_regioes(pd.DataFrame({"MUNIC_RES": ["350010"]}), MAPA)



@pytest.mark.parametrize("minimo", [-1, 1.5, True])
def test_minimo_invalido_e_rejeitado(minimo):
    with pytest.raises(ValueError, match="minimo"):
        avaliar_regioes(tabela(("350010", "350010")), MAPA, minimo=minimo)


def test_mapa_sem_colunas_obrigatorias_gera_erro_claro():
    mapa = pd.DataFrame({"municipio": ["350010"]})
    with pytest.raises(ValueError, match="regiao"):
        avaliar_regioes(tabela(("350010", "350010")), mapa)
