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



def test_pacote_territorial_csv_regioes_tem_uf_consistente_e_rotulo_coerente():
    caminho = resources.files("territorio_sus").joinpath("dados/regioes_saude.csv")
    with caminho.open("r", encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))

    regioes_por_uf = {}
    ufs_por_regiao = {}
    for linha in linhas:
        uf = linha["uf"]
        regiao = linha["regiao"]
        assert len(uf) == 2 and uf.isalpha()
        assert regiao.endswith(f" - {uf}"), (
            f"Rótulo regional incompatível com a UF: {regiao!r} / {uf!r}"
        )
        regioes_por_uf.setdefault(uf, set()).add(regiao)
        ufs_por_regiao.setdefault(regiao, set()).add(uf)

    assert len(regioes_por_uf) == 27
    assert len({(uf, regiao) for uf, regioes in regioes_por_uf.items() for regiao in regioes}) == 439
    assert all(len(ufs) == 1 for ufs in ufs_por_regiao.values())
