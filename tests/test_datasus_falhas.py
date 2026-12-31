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
