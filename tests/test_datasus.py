import struct

import pandas as pd
import pytest

from territorio_sus import datasus, dbc, mapa_do_brasil
from territorio_sus.__main__ import main


def dbf(registros):
    """Monta um DBF pequeno com MUNIC_RES e MUNIC_MOV (dados inventados)."""
    campos = [("MUNIC_RES", 6), ("MUNIC_MOV", 6)]
    cabecalho = 32 + 32 * len(campos) + 1
    dados = bytearray(struct.pack("<B3BIHH20x", 3, 26, 1, 1, len(registros), cabecalho, 13))
    for nome, tamanho in campos:
        dados += struct.pack("<11sc4xB15x", nome.encode(), b"C", tamanho)
    dados += b"\r"
    for marca, res, mov in registros:
        dados += (marca + res + mov).encode()
    return bytes(dados)


def test_descompactacao_do_exemplo_classico():
    # Exemplo que acompanha o algoritmo blast, de Mark Adler.
    assert dbc.blast(bytes.fromhex("00048224258f807f")) == b"AIAIAIAIAIAIA"


def test_le_colunas_e_ignora_apagados():
    tabela = dbc.ler_colunas(
        dbf([(" ", "354390", "353870"), ("*", "354390", "354390")]),
        ["MUNIC_RES", "MUNIC_MOV"],
    )
    assert tabela.values.tolist() == [["354390", "353870"]]


def test_coluna_que_nao_existe():
    with pytest.raises(ValueError, match="DIAG_PRINC"):
        dbc.ler_colunas(dbf([]), ["DIAG_PRINC"])


def test_arquivo_cortado():
    with pytest.raises(ValueError, match="incompleto"):
        dbc.ler_colunas(dbf([(" ", "354390", "353870")])[:-3], ["MUNIC_RES"])


@pytest.fixture
def datasus_falso(monkeypatch):
    mes = dbf([(" ", "354390", "353870"), (" ", "354390", "354390")])
    pedidos = []

    def baixar(nome):
        pedidos.append(nome)
        return mes

    monkeypatch.setattr(datasus, "baixar_arquivo", baixar)
    monkeypatch.setattr(datasus, "descompactar", lambda bruto: bruto)
    return pedidos


def test_soma_os_meses(datasus_falso):
    tabela = datasus.baixar_internacoes("sp", 2025, [2, 1], avisar=lambda _: None)
    assert datasus_falso == ["RDSP2501.dbc", "RDSP2502.dbc"]
    assert tabela["internacoes"].tolist() == [2, 2]


def test_estado_errado():
    with pytest.raises(ValueError, match="Estado"):
        datasus.baixar_internacoes("XX", 2025)


def test_comando_baixar_gera_planilha(datasus_falso, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "regioes.csv").write_text(
        "municipio,regiao\n354390,Rio Claro\n353870,Piracicaba\n", encoding="utf-8"
    )
    assert main(["baixar", "SP", "2025", "--meses", "1", "--regioes", "regioes.csv"]) == 0
    assert (tmp_path / "internacoes_SP_2025_meses_01.csv").is_file()
    regioes = pd.read_excel(tmp_path / "resultado_SP_2025_meses_01.xlsx", sheet_name="Regiões")
    rio_claro = regioes[regioes["Região"] == "Rio Claro"].iloc[0]
    assert rio_claro["% na própria região"] == 50


def test_sem_lista_usa_a_do_pacote(datasus_falso, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["baixar", "SP", "2025", "--meses", "1"]) == 0
    regioes = pd.read_excel(tmp_path / "resultado_SP_2025_meses_01.xlsx", sheet_name="Regiões")
    assert len(regioes) == 62


def test_brasil_retoma_de_onde_parou(tmp_path, monkeypatch):
    pedidos = []
    falhar = {"RDBA2501.dbc"}

    def baixar(nome):
        pedidos.append(nome)
        if nome in falhar:
            falhar.remove(nome)
            raise OSError("caiu a internet")
        return dbf([(" ", "354390", "354390")])

    monkeypatch.setattr(datasus, "baixar_arquivo", baixar)
    monkeypatch.setattr(datasus, "descompactar", lambda bruto: bruto)
    parcial = tmp_path / "parcial.csv"

    with pytest.raises(OSError):
        datasus.baixar_brasil(2025, [1], parcial=parcial, avisar=lambda _: None)
    assert parcial.is_file()

    pedidos.clear()
    tabela = datasus.baixar_brasil(2025, [1], parcial=parcial, avisar=lambda _: None)
    assert pedidos[0] == "RDBA2501.dbc"
    assert tabela["internacoes"].sum() == len(datasus.UFS) == 27
    assert not parcial.exists()


def test_comando_brasil(datasus_falso, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["baixar", "BR", "2025", "--meses", "1"]) == 0
    assert len(datasus_falso) == 27
    assert not (tmp_path / "parcial_BR_2025_meses_01.csv").exists()
    regioes = pd.read_excel(tmp_path / "resultado_BR_2025_meses_01.xlsx", sheet_name="Regiões")
    assert len(regioes) == 439


def test_lista_do_pacote():
    mapa = mapa_do_brasil()
    assert len(mapa) == mapa.municipio.nunique() == 5572
    assert mapa.regiao.nunique() == 439
    assert mapa.uf.nunique() == 27
    assert len(mapa_do_brasil("ac")) == 22
