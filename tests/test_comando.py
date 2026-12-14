import pandas as pd

from territorio_sus.__main__ import main


def escrever(pasta, nome, texto, codificacao="utf-8"):
    caminho = pasta / nome
    caminho.write_text(texto, encoding=codificacao)
    return str(caminho)


def test_gera_planilha(tmp_path):
    internacoes = escrever(
        tmp_path,
        "i.csv",
        "MUNIC_RES,MUNIC_MOV,OUTRA\n350010,350010,x\n350010,350030,x\n",
    )
    regioes = escrever(
        tmp_path,
        "r.csv",
        "municipio;regiao\n350010;São João\n350030;Limeira\n",
        "latin-1",
    )
    saida = tmp_path / "s.xlsx"
    assert main([internacoes, regioes, "-o", str(saida)]) == 0
    abas = pd.read_excel(saida, sheet_name=None)
    assert list(abas) == ["Regiões", "Para onde vão", "Contagem", "Avisos"]
    destino = abas["Para onde vão"].iloc[0]
    assert (destino["Região"], destino["Foram para"]) == ("São João", "Limeira")
    assert destino["% das saídas"] == 100


def test_coluna_faltando(tmp_path, capsys):
    errado = escrever(tmp_path, "i.csv", "A,B\n1,2\n")
    regioes = escrever(tmp_path, "r.csv", "municipio,regiao\n350010,A\n")
    assert main([errado, regioes, "-o", str(tmp_path / "s.xlsx")]) == 1
    assert "faltam as colunas" in capsys.readouterr().err
