"""Equador (INEC). Os dados destes testes são sintéticos."""

import zipfile

import pandas as pd
import pytest

from territorio_sus import AdaptadorINECEgresos, ler_egresos_inec, mapa_do_equador
from territorio_sus.__main__ import analisar_equador, main
from territorio_sus.cid import ler_filtro

CABECALHO = "prov_ubi,cant_ubi,prov_res,cant_res,anio_egr,cau_cie10\n"
LINHAS = [
    "17,1701,17,1701,2025,I219",   # Quito atendido em Quito
    "17,1701,09,0901,2025,I219",   # Guayaquil atendido em Quito
    "09,0901,09,0901,2025,K922",
    "17,1701,88,8800,2025,K922",   # exterior
    "01,0101,01,0101,2024,K922",   # zero à esquerda
]


def escrever(pasta, linhas=LINHAS, nome="egresos.csv"):
    arquivo = pasta / nome
    arquivo.write_text(CABECALHO + "\n".join(linhas) + "\n", encoding="utf-8")
    return arquivo


def test_mapa_oficial_tem_24_provincias_e_zona_em_estudo():
    mapa = mapa_do_equador()
    assert mapa.municipio.is_unique
    assert mapa.municipio.str.fullmatch(r"[0-9]{4}").all()
    assert {"0101", "0901", "1701"} <= set(mapa.municipio)
    provincias = set(mapa.municipio.str[:2])
    assert {f"{n:02d}" for n in range(1, 25)} <= provincias
    assert mapa_do_equador("canton").regiao.is_unique
    with pytest.raises(ValueError):
        mapa_do_equador("parroquia")


def test_leitura_em_blocos_nao_perde_registros(tmp_path):
    arquivo = escrever(tmp_path)
    inteiro = ler_egresos_inec(arquivo)
    em_blocos = ler_egresos_inec(arquivo, tamanho_bloco=1)
    pd.testing.assert_frame_equal(inteiro, em_blocos)
    assert inteiro.internacoes.sum() == 5


def test_le_zip_publicado_sem_extrair(tmp_path):
    arquivo = escrever(tmp_path)
    pacote = tmp_path / "datos.zip"
    with zipfile.ZipFile(pacote, "w") as z:
        z.write(arquivo, "BDD_Egresos_2025/Egresos_hospitalarios_2025.csv")
        z.writestr("BDD_Camas_2025/Camas_hospitalarias_2025.csv", "a,b\n1,2\n")
    assert ler_egresos_inec(pacote).internacoes.sum() == 5


def test_filtros_de_ano_e_doenca(tmp_path):
    arquivo = escrever(tmp_path)
    assert ler_egresos_inec(arquivo, anos=[2024]).internacoes.sum() == 1
    assert ler_egresos_inec(arquivo, faixas=ler_filtro("I21")).internacoes.sum() == 2
    with pytest.raises(ValueError):
        ler_egresos_inec(arquivo, anos=[1990])


def test_coluna_ausente_e_erro_claro(tmp_path):
    arquivo = tmp_path / "x.csv"
    arquivo.write_text("cant_res,anio_egr\n1701,2025\n", encoding="utf-8")
    with pytest.raises(ValueError, match="cant_ubi"):
        ler_egresos_inec(arquivo)


def test_fluxo_e_exterior_contado_a_parte(tmp_path):
    tabela = ler_egresos_inec(escrever(tmp_path), anos=[2025])
    resultado = analisar_equador(tabela)
    regioes = resultado.regioes.set_index("regiao")
    assert regioes.loc["PICHINCHA - EC", "de_fora"] == 2
    assert regioes.loc["GUAYAS - EC", "atendidas_fora"] == 1
    assert resultado.resumo["residencia_exterior"] == 1
    assert resultado.resumo["total"] == resultado.resumo["usados"] == 4
    assert resultado.resumo["pct_dentro_geral"] == pytest.approx(100 * 2 / 3)


def test_codigo_desconhecido_nao_some(tmp_path):
    linhas = ["17,1701,77,7777,2025,I219", "17,1701,17,,2025,I219"]
    resultado = analisar_equador(ler_egresos_inec(escrever(tmp_path, linhas)))
    assert resultado.resumo["residencia_fora_do_dpa"] == 1
    assert resultado.resumo["fora_codigo_invalido"] == 1
    assert resultado.resumo["total"] == 2


def test_adaptador_gera_fluxos_comuns(tmp_path):
    fluxos = AdaptadorINECEgresos().adaptar(ler_egresos_inec(escrever(tmp_path)))
    assert sum(f.count for f in fluxos) == 5
    assert {f.country_code for f in fluxos} == {"EC"}
    assert {f.period for f in fluxos} == {"2024", "2025"}


def test_comando_gera_planilha(tmp_path, capsys):
    saida = tmp_path / "r.xlsx"
    assert main(["equador", str(escrever(tmp_path)), "--ano", "2025", "-o", str(saida)]) == 0
    assert saida.is_file()
    assert "exterior" in capsys.readouterr().out
    assert main(["equador", str(tmp_path / "nao_existe.zip")]) == 1
    assert main(["equador", str(escrever(tmp_path)), "--ano", "2025", "1990"]) == 1


@pytest.mark.parametrize("contagem", [1.9, -1, True, None, float("nan"), "2"])
def test_adaptador_recusa_contagem_que_nao_e_inteira(contagem):
    tabela = pd.DataFrame(
        {"cant_res": ["1701"], "cant_ubi": ["0901"], "anio_egr": ["2025"],
         "internacoes": pd.Series([contagem], dtype=object)}
    )
    with pytest.raises(ValueError, match="internacoes"):
        AdaptadorINECEgresos().adaptar(tabela)


def test_ano_diferente_de_2025_gera_aviso(tmp_path, capsys):
    arquivo = escrever(tmp_path)
    assert main(["equador", str(arquivo), "--ano", "2024", "-o", str(tmp_path / "a.xlsx")]) == 0
    assert "DPA 2025" in capsys.readouterr().out
    assert main(["equador", str(arquivo), "--ano", "2025", "-o", str(tmp_path / "b.xlsx")]) == 0
    assert "DPA 2025" not in capsys.readouterr().out
