from territorio_sus.capacidades import formatar_capacidades, listar_capacidades
from territorio_sus.__main__ import main


def test_registro_descreve_somente_brasil_implementado():
    capacidades = listar_capacidades()
    assert capacidades
    assert {item.pais for item in capacidades} == {"BR"}
    assert all(item.estado == "IMPLEMENTED" for item in capacidades)


def test_pais_sem_adaptador_nao_aparece_como_implementado():
    assert listar_capacidades("CL") == ()
    assert "Nenhuma capacidade implementada" in formatar_capacidades("CL")


def test_comando_capacidades_no_ponto_central(capsys):
    assert main(["capacidades", "--pais", "BR"]) == 0
    saida = capsys.readouterr().out
    assert "fluxos_internacao_sih" in saida
    assert "SIH/SUS" in saida


def test_comando_capacidades_pais_invalido(capsys):
    assert main(["capacidades", "--pais", "BRA"]) == 1
    assert "código de duas letras" in capsys.readouterr().err
