import csv
from collections import Counter
from importlib import resources


def test_pacote_territorial_csv_integridade_de_todos_os_registros():
    caminho = resources.files("territorio_sus").joinpath("dados/regioes_saude.csv")
    with caminho.open("r", encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))

    assert linhas, "CSV territorial vazio"
    assert all(set(linha) == {"municipio", "regiao", "uf"} for linha in linhas)
    assert all(linha["municipio"].strip() for linha in linhas)
    assert all(linha["regiao"].strip() for linha in linhas)
    assert all(linha["uf"].strip() for linha in linhas)
    assert all(linha["municipio"].isdigit() for linha in linhas)
    assert all(len(linha["municipio"]) == 6 for linha in linhas)
    assert all(len(linha["uf"]) == 2 and linha["uf"].isalpha() for linha in linhas)

    codigos = [linha["municipio"] for linha in linhas]
    assert len(codigos) == len(set(codigos)), "Código municipal duplicado"
    associacoes = {}
    for linha in linhas:
        associacoes.setdefault(linha["municipio"], set()).add((linha["uf"], linha["regiao"]))
    assert all(len(vinculos) == 1 for vinculos in associacoes.values())


def test_pacote_territorial_csv_nao_contem_regiao_vazia_ou_sem_identificacao():
    caminho = resources.files("territorio_sus").joinpath("dados/regioes_saude.csv")
    with caminho.open("r", encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    regioes = {(linha["uf"], linha["regiao"]) for linha in linhas}
    assert all(uf and regiao for uf, regiao in regioes)
    assert len(regioes) == len({(linha["uf"], linha["regiao"]) for linha in linhas})
