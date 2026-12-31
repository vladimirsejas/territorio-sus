"""México (SAEH): registros sintéticos; nenhum dado real entra no repositório."""

import zipfile

import pandas as pd
import pytest

from territorio_sus.__main__ import analisar_mexico, main
from territorio_sus.adaptadores import ler_catalogo_clues, ler_egresos_saeh

def chave(n):
    return f"HOSPITAL{n:03d}"


LINHAS = [
    # anio_base, clues, entidad, afecprin
    ("2024", chave(1), "01", "I219"),
    ("2024", chave(1), "01", "J180"),
    ("2024", chave(9), "01", "I219"),
    ("2024", chave(1), "09", "J180"),
    ("2024", chave(1), "37", "J180"),
    ("2024", chave(1), "38", "J180"),
    ("2024", chave(1), "39", "J180"),
    ("2024", chave(1), "77", "J180"),
    ("2024", chave(1), "88", "J180"),
    ("2024", chave(1), "99", "J180"),
    ("2024", "SEMDADO0001", "01", "J180"),
    ("2008", chave(9), "09", "I219"),
]


@pytest.fixture
def arquivos(tmp_path):
    catalogo = tmp_path / "clues.csv"
    linhas = [(chave(n), f"{n:02d}", f"ESTADO {n:02d}") for n in range(1, 33)]
    # Defeitos do arquivo publicado: linha sem dado e linha com colunas deslocadas.
    linhas += [("SEMDADO0001", "sin dato", "sin dato"), ('NOME SOLTO"', "ESTADO 01", "001")]
    pd.DataFrame(linhas, columns=["clues", "clave_entidad", "nombre_entidad"]).to_csv(
        catalogo, index=False
    )
    base = tmp_path / "base.zip"
    csv = '"anio_base","clues","entidad","afecprin"\n' + "".join(
        ",".join(f'"{v}"' for v in linha) + "\n" for linha in LINHAS
    )
    with zipfile.ZipFile(base, "w") as pacote:
        pacote.writestr("Base.csv", csv)
    return base, catalogo


def test_fluxos_e_contagens_a_parte(arquivos):
    base, catalogo = arquivos
    tabela = ler_egresos_saeh(base, anos=[2024], tamanho_bloco=3)
    r = analisar_mexico(tabela, ler_catalogo_clues(catalogo))
    um = r.regioes.set_index("regiao").loc["ESTADO 01 - MX"]
    assert um.internacoes_residentes == 3
    assert um.atendidas_dentro == 2
    assert um.de_fora == 1  # só o morador do estado 09; códigos especiais não são estados
    assert r.resumo["total"] == 11
    assert r.resumo["usados"] == 4
    assert r.resumo["residencia_sem_estado"] == 6
    assert r.resumo["hospital_fora_do_catalogo"] == 1
    for codigo in ("37", "38", "39", "77", "88", "99"):
        assert r.resumo[f"residencia_entidad_{codigo}"] == 1
    assert any("37 (Estados Unidos de América): 1" in a for a in r.avisos)
    assert any("77 (Se ignora): 1" in a for a in r.avisos)
    assert any("88 (No aplica): 1" in a for a in r.avisos)
    assert any("99 (No especificado): 1" in a for a in r.avisos)


def test_filtro_de_doenca_e_todos_os_anos(arquivos):
    base, _ = arquivos
    assert ler_egresos_saeh(base).internacoes.sum() == 12
    # afecprin é a reseleção da afección principal, não DIAG_INI.
    assert ler_egresos_saeh(base, faixas=[("I21", "I21")]).internacoes.sum() == 3


def test_comando_completo(arquivos, tmp_path, capsys):
    base, catalogo = arquivos
    saida = tmp_path / "mx.xlsx"
    assert main(["mexico", str(base), "--catalogo", str(catalogo), "-o", str(saida)]) == 0
    assert saida.is_file()
    assert "Atendidos no próprio estado" in capsys.readouterr().out


def test_erros_claros(arquivos, tmp_path, capsys):
    base, catalogo = arquivos
    assert main(["mexico", str(base), "--catalogo", str(tmp_path / "nao.csv")]) == 1
    assert main(["mexico", str(base), "--catalogo", str(catalogo), "--ano", "1999"]) == 1
    ruim = tmp_path / "ruim.csv"
    ruim.write_text("a,b\n1,2\n")
    assert main(["mexico", str(ruim), "--catalogo", str(catalogo)]) == 1
    assert "Erro" in capsys.readouterr().err



def test_tamanho_bloco_invalido(arquivos):
    base, _ = arquivos
    with pytest.raises(ValueError, match="tamanho_bloco"):
        ler_egresos_saeh(base, tamanho_bloco=0)
