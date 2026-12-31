import csv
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


def test_manifesto_de_proveniencia_confere_hash_e_fonte_oficial():
    import hashlib
    import json

    base = resources.files("territorio_sus").joinpath("dados")
    csv_path = base.joinpath("regioes_saude.csv")
    manifest_path = base.joinpath("regioes_saude.proveniencia.json")
    names_path = base.joinpath("regioes_saude_nomes.json")
    manifesto = json.loads(manifest_path.read_text(encoding="utf-8"))
    conteudo = csv_path.read_bytes()
    linhas = list(csv.DictReader(conteudo.decode("utf-8").splitlines()))
    codigos = {linha["municipio"] for linha in linhas}

    assert manifesto["publisher"].startswith("Ministério da Saúde")
    assert manifesto["resource_id"] == "3bd28e64-0a82-44d9-8de1-4894634f2b6a"
    assert manifesto["packaged_csv"]["rows"] == 5571
    assert manifesto["packaged_csv"]["municipalities"] == 5571
    assert "510183" in codigos
    assert "530000" not in codigos
    assert manifesto["exceptions"][0]["municipio"] == "510183"
    assert manifesto["exceptions"][0]["origem"]["branch"] == "main"
    assert hashlib.sha256(names_path.read_bytes()).hexdigest() == manifesto["canonical_region_names"]["sha256"]
    assert manifesto["packaged_csv"]["states"] == 27
    assert manifesto["packaged_csv"]["health_regions"] == 439
    assert hashlib.sha256(conteudo).hexdigest() == manifesto["packaged_csv"]["sha256"]
