from territorio_sus.capacidades import formatar_capacidades, listar_capacidades
from territorio_sus.__main__ import main


def test_registro_descreve_somente_brasil_implementado():
    capacidades = listar_capacidades()
    assert capacidades
    assert {item.pais for item in capacidades} == {"BR", "CL", "EC", "MX"}
    assert all(item.estado == "IMPLEMENTED" for item in capacidades)


def test_capacidade_chilena_descreve_egresos_sem_inventar_fluxo():
    capacidades = listar_capacidades("CL")
    assert len(capacidades) == 1
    assert capacidades[0].identificador == "egresos_hospitalares_deis"
    assert "não a comuna de atendimento" in " ".join(capacidades[0].limitacoes)
    assert "egreso hospitalario" in " ".join(capacidades[0].limitacoes)


def test_comando_capacidades_no_ponto_central(capsys):
    assert main(["capacidades", "--pais", "BR"]) == 0
    saida = capsys.readouterr().out
    assert "fluxos_internacao_sih" in saida
    assert "SIH/SUS" in saida


def test_comando_capacidades_pais_invalido(capsys):
    assert main(["capacidades", "--pais", "BRA"]) == 1
    assert "código de duas letras" in capsys.readouterr().err
