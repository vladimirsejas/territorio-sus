import ftplib

import pytest

from territorio_sus import datasus


def test_download_retries_after_transient_connection_failure(monkeypatch):
    attempts = []

    class FakeFTP:
        def __init__(self, *args, **kwargs):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def login(self):
            attempts.append("login")
            if len(attempts) == 1:
                raise ftplib.error_temp("421 temporary unavailable")
        def retrbinary(self, command, callback):
            assert command.endswith("RDSP2501.dbc")
            callback(b"complete-dbc")

    monkeypatch.setattr(datasus.ftplib, "FTP", FakeFTP)
    monkeypatch.setattr(datasus.time, "sleep", lambda _: None)

    assert datasus.baixar_arquivo("RDSP2501.dbc", tentativas=2, espera=0) == b"complete-dbc"
    assert len(attempts) == 2


def test_download_rejects_missing_remote_file_without_retry(monkeypatch):
    attempts = []

    class FakeFTP:
        def __init__(self, *args, **kwargs):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def login(self):
            pass
        def retrbinary(self, command, callback):
            attempts.append(command)
            raise ftplib.error_perm("550 file unavailable")

    monkeypatch.setattr(datasus.ftplib, "FTP", FakeFTP)
    with pytest.raises(ValueError, match="não tem o arquivo"):
        datasus.baixar_arquivo("RDXX2501.dbc", tentativas=3, espera=0)
    assert len(attempts) == 1


def test_download_reports_exhausted_transient_retries(monkeypatch):
    class FakeFTP:
        def __init__(self, *args, **kwargs):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def login(self):
            raise OSError("connection reset")

    monkeypatch.setattr(datasus.ftplib, "FTP", FakeFTP)
    monkeypatch.setattr(datasus.time, "sleep", lambda _: None)
    with pytest.raises(OSError, match="Não foi possível baixar"):
        datasus.baixar_arquivo("RDSP2501.dbc", tentativas=2, espera=0)


@pytest.mark.parametrize("tentativas", [0, -1, True, 1.5])
def test_download_rejects_invalid_retry_count_before_network(monkeypatch, tentativas):
    class FakeFTP:
        def __init__(self, *args, **kwargs):
            raise AssertionError("FTP não deveria ser chamado")

    monkeypatch.setattr(datasus.ftplib, "FTP", FakeFTP)
    with pytest.raises(ValueError, match="tentativas"):
        datasus.baixar_arquivo("RDSP2501.dbc", tentativas=tentativas, espera=0)


@pytest.mark.parametrize("espera", [-1, True, float("inf"), float("-inf"), float("nan")])
def test_download_rejects_invalid_retry_delay_before_network(monkeypatch, espera):
    class FakeFTP:
        def __init__(self, *args, **kwargs):
            raise AssertionError("FTP não deveria ser chamado")

    monkeypatch.setattr(datasus.ftplib, "FTP", FakeFTP)
    with pytest.raises(ValueError, match="espera"):
        datasus.baixar_arquivo("RDSP2501.dbc", tentativas=1, espera=espera)


def test_baixar_internacoes_fails_closed_when_month_download_is_missing(monkeypatch):
    monkeypatch.setattr(
        datasus, "baixar_arquivo",
        lambda nome: (_ for _ in ()).throw(ValueError("arquivo ausente")),
    )
    with pytest.raises(ValueError, match="arquivo ausente"):
        datasus.baixar_internacoes("SP", 2025, [1, 2], avisar=lambda _: None)


def test_partial_download_write_permission_error_is_not_silenced(tmp_path, monkeypatch):
    def fail_replace(source, destination):
        raise PermissionError("sem permissão")

    monkeypatch.setattr(datasus, "baixar_internacoes", lambda *args, **kwargs: __import__("pandas").DataFrame({
        "MUNIC_RES": ["354390"], "MUNIC_MOV": ["354390"], "internacoes": [1]
    }))
    monkeypatch.setattr(datasus.os, "replace", fail_replace)

    with pytest.raises(PermissionError, match="sem permissão"):
        datasus.baixar_brasil(
            2025, [1], parcial=tmp_path / "parcial.csv", avisar=lambda _: None
        )


@pytest.mark.parametrize("ano", [True, 2025.5, "2025", 2007])
def test_download_rejeita_ano_invalido_antes_da_rede(monkeypatch, ano):
    monkeypatch.setattr(
        datasus, "baixar_arquivo",
        lambda *_: (_ for _ in ()).throw(AssertionError("rede não deveria ser chamada")),
    )
    with pytest.raises(ValueError, match="ano"):
        datasus.baixar_internacoes("SP", ano, [1], avisar=lambda _: None)


@pytest.mark.parametrize("meses", [[0], [13], [-1], [1.5], [True], ["1"]])
def test_download_rejeita_mes_invalido_antes_da_rede(monkeypatch, meses):
    monkeypatch.setattr(
        datasus, "baixar_arquivo",
        lambda *_: (_ for _ in ()).throw(AssertionError("rede não deveria ser chamada")),
    )
    with pytest.raises(ValueError, match="meses"):
        datasus.baixar_internacoes("SP", 2025, meses, avisar=lambda _: None)


def test_download_brasil_valida_periodo_antes_de_iniciar_estados(monkeypatch):
    monkeypatch.setattr(
        datasus, "baixar_internacoes",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("nenhum estado deveria ser processado")
        ),
    )
    with pytest.raises(ValueError, match="meses"):
        datasus.baixar_brasil(2025, [1, 13], avisar=lambda _: None)


@pytest.mark.parametrize("ano", [True, 2025.5, "2025", 2007])
def test_download_brasil_rejeita_ano_invalido_antes_de_ler_parcial_ou_processar_uf(
    monkeypatch, tmp_path, ano
):
    def forbidden(*args, **kwargs):
        raise AssertionError("nenhum estado deve ser processado")

    monkeypatch.setattr(datasus, "baixar_internacoes", forbidden)
    parcial = tmp_path / "parcial.csv"
    parcial.write_text("conteudo que não deve ser lido", encoding="utf-8")

    with pytest.raises(ValueError, match="ano"):
        datasus.baixar_brasil(
            ano, [1], parcial=parcial, avisar=lambda _: None
        )
    assert parcial.read_text(encoding="utf-8") == "conteudo que não deve ser lido"


def test_download_brasil_accepts_none_and_empty_months_as_all_months(monkeypatch):
    chamadas = []

    def fake(uf, ano, meses, **kwargs):
        chamadas.append((uf, ano, tuple(meses)))
        return __import__("pandas").DataFrame({
            "MUNIC_RES": ["350010"], "MUNIC_MOV": ["350010"], "internacoes": [1]
        })

    monkeypatch.setattr(datasus, "baixar_internacoes", fake)
    datasus.baixar_brasil(2025, None, avisar=lambda _: None)
    assert len(chamadas) == len(datasus.UFS)
    assert all(meses == tuple(range(1, 13)) for _, _, meses in chamadas)

    chamadas.clear()
    datasus.baixar_brasil(2025, [], avisar=lambda _: None)
    assert len(chamadas) == len(datasus.UFS)
    assert all(meses == tuple(range(1, 13)) for _, _, meses in chamadas)

@pytest.mark.parametrize(
    "conteudo, mensagem",
    [
        ("uf,MUNIC_RES,MUNIC_MOV\nAC,120001,120001\n", "exatamente as colunas"),
        ("uf,MUNIC_RES,MUNIC_MOV,internacoes\nXX,120001,120001,2\n", "UF desconhecida"),
        ("uf,MUNIC_RES,MUNIC_MOV,internacoes\nAC,,120001,2\n", "vazia"),
        ("uf,MUNIC_RES,MUNIC_MOV,internacoes\nAC,120001,120001,-1\n", "contagem"),
        ("uf,MUNIC_RES,MUNIC_MOV,internacoes\nAC,120001,120001,1.5\n", "contagem"),
        ("uf,MUNIC_RES,MUNIC_MOV,internacoes\nAC,120001,120001,NaN\n", "contagem"),
        (
            "uf,MUNIC_RES,MUNIC_MOV,internacoes\nAC,120001,120001,2\n"
            "AC,120001,120001,3\n",
            "duplicadas",
        ),
    ],
)
def test_baixar_brasil_rejeita_checkpoint_invalido_antes_de_pular_uf(
    tmp_path, monkeypatch, conteudo, mensagem
):
    parcial = tmp_path / "parcial.csv"
    parcial.write_text(conteudo, encoding="utf-8")
    monkeypatch.setattr(
        datasus, "baixar_internacoes",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("não deve iniciar downloads com checkpoint inválido")
        ),
    )
    with pytest.raises(ValueError, match=mensagem):
        datasus.baixar_brasil(2025, [1], parcial=parcial, avisar=lambda _: None)


def test_baixar_brasil_resume_uses_only_validated_completed_states(
    tmp_path, monkeypatch
):
    import pandas as pd

    parcial = tmp_path / "parcial.csv"
    pd.DataFrame({
        "uf": ["AC"],
        "MUNIC_RES": ["120001"],
        "MUNIC_MOV": ["120001"],
        "internacoes": [7],
    }).to_csv(parcial, index=False)
    chamadas = []

    def fake(uf, ano, meses, **kwargs):
        chamadas.append(uf)
        return pd.DataFrame({
            "MUNIC_RES": ["350010"],
            "MUNIC_MOV": ["350010"],
            "internacoes": [1],
        })

    monkeypatch.setattr(datasus, "baixar_internacoes", fake)
    resultado = datasus.baixar_brasil(
        2025, [1], parcial=parcial, avisar=lambda _: None, manter_parcial=True
    )
    assert "AC" not in chamadas
    assert len(chamadas) == len(datasus.UFS) - 1
    assert resultado["internacoes"].sum() == 7 + len(datasus.UFS) - 1
