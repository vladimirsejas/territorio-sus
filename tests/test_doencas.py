import struct

import pandas as pd
import pytest

from territorio_sus import datasus
from territorio_sus.__main__ import ler_anos, main
from territorio_sus.cid import ler_filtro, nome_do_filtro, selecionar


def dbf(registros):
    """DBF pequeno com município de moradia, de atendimento e diagnóstico (inventados)."""
    campos = [("MUNIC_RES", 6), ("MUNIC_MOV", 6), ("DIAG_PRINC", 4)]
    cabecalho = 32 + 32 * len(campos) + 1
    tamanho = 1 + sum(t for _, t in campos)
    dados = bytearray(struct.pack("<B3BIHH20x", 3, 26, 1, 1, len(registros), cabecalho, tamanho))
    for nome, t in campos:
        dados += struct.pack("<11sc4xB15x", nome.encode(), b"C", t)
    dados += b"\r"
    for res, mov, cid in registros:
        dados += (" " + res + mov + cid.ljust(4)).encode()
    return bytes(dados)


MES = dbf([
    ("354390", "354390", "I219"),
    ("354390", "353870", "I64"),
    ("354390", "353870", "C509"),
    ("354390", "354390", "J18"),
])


@pytest.fixture
def datasus_falso(monkeypatch, tmp_path):
    pedidos = []

    def baixar(nome):
        pedidos.append(nome)
        return MES

    monkeypatch.setattr(datasus, "baixar_arquivo", baixar)
    monkeypatch.setattr(datasus, "descompactar", lambda bruto: bruto)
    monkeypatch.chdir(tmp_path)
    return pedidos


@pytest.mark.parametrize("filtro, esperado", [
    ("I21", [True, False, False, False, False]),
    ("I21.9", [True, False, False, False, False]),
    ("I60-I69", [False, True, False, False, False]),
    ("I00-I99", [True, True, False, False, False]),
    ("c50,j18", [False, False, True, True, False]),
])
def test_selecionar(filtro, esperado):
    diagnosticos = pd.Series(["I219", "I64", "C509", "J18", None])
    assert selecionar(diagnosticos, ler_filtro(filtro)).tolist() == esperado


@pytest.mark.parametrize("errado", ["", "coração", "I", "I69-I60", "I21-"])
def test_filtro_invalido(errado):
    with pytest.raises(ValueError):
        ler_filtro(errado)


def test_nome_do_filtro():
    assert nome_do_filtro(ler_filtro(["I21", "I60-I69"])) == "I21_I60-I69"


def test_anos():
    assert ler_anos(["2022-2024"]) == [2022, 2023, 2024]
    assert ler_anos(["2024", "2022", "2024"]) == [2022, 2024]
    with pytest.raises(ValueError):
        ler_anos(["2024-2022"])


def test_download_sem_filtro_nao_le_diagnostico(datasus_falso):
    tabela = datasus.baixar_internacoes("SP", 2025, [1], avisar=lambda _: None)
    assert tabela["internacoes"].sum() == 4


def test_download_com_filtro(datasus_falso):
    tabela = datasus.baixar_internacoes("SP", 2025, [1], avisar=lambda _: None, doencas=["I00-I99"])
    assert tabela.values.tolist() == [["354390", "353870", 1], ["354390", "354390", 1]]


def test_filtro_sem_nenhum_caso(datasus_falso):
    tabela = datasus.baixar_internacoes("SP", 2025, [1], avisar=lambda _: None, doencas=["A90"])
    assert tabela.empty
    assert list(tabela.columns) == ["MUNIC_RES", "MUNIC_MOV", "internacoes"]


def test_comando_varios_anos_doenca_e_csv(datasus_falso, tmp_path):
    assert main(["baixar", "SP", "2022-2024", "--meses", "1", "--doenca", "I00-I99", "--csv"]) == 0
    assert datasus_falso == ["RDSP2201.dbc", "RDSP2301.dbc", "RDSP2401.dbc"]
    base = "resultado_SP_2022-2024_meses_01_cid_I00-I99"
    contagem = pd.read_excel(tmp_path / f"{base}.xlsx", sheet_name="Contagem")
    valores = dict(zip(contagem["O que foi contado"], contagem["Valor"]))
    assert valores["Internações lidas"] == 6
    assert valores["Filtro CID-10 (diagnóstico principal)"] == "I00-I99"
    regioes = pd.read_csv(tmp_path / f"{base}_regioes.csv", encoding="utf-8-sig")
    assert regioes.internacoes_residentes.sum() == 6
    assert (tmp_path / f"{base}_destinos.csv").is_file()


def test_sem_opcoes_novas_nomes_e_abas_como_antes(datasus_falso, tmp_path):
    assert main(["baixar", "SP", "2025", "--meses", "1"]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "internacoes_SP_2025_meses_01.csv", "resultado_SP_2025_meses_01.xlsx"]
    contagem = pd.read_excel(tmp_path / "resultado_SP_2025_meses_01.xlsx", sheet_name="Contagem")
    assert len(contagem) == 7


def test_brasil_varios_anos_retoma(monkeypatch, tmp_path):
    pedidos, falhar = [], {"RDAC2401.dbc"}

    def baixar(nome):
        pedidos.append(nome)
        if nome in falhar:
            falhar.remove(nome)
            raise OSError("caiu a internet")
        return MES

    monkeypatch.setattr(datasus, "baixar_arquivo", baixar)
    monkeypatch.setattr(datasus, "descompactar", lambda bruto: bruto)
    monkeypatch.chdir(tmp_path)
    comando = ["baixar", "BR", "2023-2024", "--meses", "1"]
    assert main(comando) == 1
    pedidos.clear()
    assert main(comando) == 0
    assert all(nome.endswith("2401.dbc") for nome in pedidos)  # 2023 não é baixado de novo
    assert not list(tmp_path.glob("parcial_*"))


def test_arquivo_proprio_com_filtro(tmp_path):
    (tmp_path / "i.csv").write_text(
        "MUNIC_RES,MUNIC_MOV,DIAG_PRINC\n350010,350010,I219\n350010,350030,J18\n", encoding="utf-8")
    (tmp_path / "r.csv").write_text("municipio,regiao\n350010,A\n350030,B\n", encoding="utf-8")
    saida = tmp_path / "s.xlsx"
    assert main([str(tmp_path / "i.csv"), str(tmp_path / "r.csv"), "-o", str(saida),
                 "--doenca", "I21", "--csv"]) == 0
    regioes = pd.read_csv(tmp_path / "s_regioes.csv", encoding="utf-8-sig")
    assert regioes.internacoes_residentes.tolist() == [1, 0]
