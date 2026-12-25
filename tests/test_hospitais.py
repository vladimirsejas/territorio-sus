import pandas as pd

from territorio_sus import hospitais as h

REGIAO_DE = {"350010": "A - SP", "350020": "B - SP"}


def leitos():
    return pd.DataFrame({"CODUFMUN": ["350010", "350010", "350020"],
                         "TP_LEITO": ["1", "3", "2"], "CODLEITO": ["03", "75", "33"],
                         "QT_EXIST": ["12", "10", "30"], "QT_SUS": ["6", "8", "20"]})


def rd(n, res, mov, diag="I21", espec="03", uti=0, morte="0", ident="1"):
    return pd.DataFrame({"MUNIC_RES": [res] * n, "MUNIC_MOV": [mov] * n, "DIAG_PRINC": [diag] * n,
                         "ESPEC": [espec] * n, "IDENT": [ident] * n, "DIAS_PERM": ["4"] * n,
                         "UTI_MES_TO": [str(uti)] * n, "MORTE": [morte] * n})


def valores(linhas, tema, territorio):
    return {i: v for t, r, i, v in linhas if t == tema and r == territorio}


def test_contagens_pequenas_nao_aparecem():
    assert h.contar(3) == "menos de 5" and h.contar(0) == "0" and h.contar(7) == "7"
    assert h.percentual(3, 100) == "—" and h.percentual(98, 100) == "—"
    assert h.percentual(10, 19) == "—" and h.percentual(25, 100) == "25,0%"


def test_leitos_e_uti():
    v = valores(h.linhas_de_leitos(leitos(), REGIAO_DE, ["A - SP", "SP"]), "leitos", "A - SP")
    assert v["Leitos de UTI"] == "10 no total, 8 do SUS"
    assert v["Todos os leitos"] == "22 no total, 14 do SUS"


def test_saidas_com_e_sem_leito_na_regiao():
    aih = h.resumir_aih(pd.concat([
        rd(30, "350010", "350010"), rd(10, "350010", "350020", espec="01", uti=2),
        rd(10, "350010", "350020", espec="03"),
    ]), REGIAO_DE)
    linhas = h.linhas_de_internacoes(aih, leitos(), REGIAO_DE, ["A - SP", "SP"], "SP")
    v = valores(linhas, "internacoes", "A - SP")
    assert v["Atendidas na própria região"] == "60,0%"
    assert v["1º destino de quem sai"] == "B - SP: 100,0% das saídas"
    v = valores(linhas, "leitos", "A - SP")
    assert v["Saídas em leitos cirúrgicos"] == "10; há 6 leitos SUS desse tipo na região"
    assert v["Saídas em leitos clínicos"] == "10; não há leito SUS desse tipo cadastrado na região"
    assert v["Saídas que usaram UTI"] == "10; há 8 leitos SUS de UTI na região"
    assert valores(linhas, "cuidado", "A - SP")["Circulatórias: permanência média"] == "4,0 dias"


def test_longa_permanencia_nao_entra_no_cuidado():
    aih = h.resumir_aih(rd(30, "350010", "350010", ident="5"), REGIAO_DE)
    linhas = h.linhas_de_internacoes(aih, leitos(), REGIAO_DE, ["A - SP"], "SP")
    assert valores(linhas, "cuidado", "A - SP")["Circulatórias: internações"] == "0"


def test_cancer_so_com_moradia_preenchida():
    apac = pd.DataFrame({"AP_MUNPCN": ["350010"] * 30, "AP_UFMUN": ["350020"] * 30})
    soma, com_moradia, total = h.resumir_apac(apac, REGIAO_DE)
    v = valores(h.linhas_de_cancer("Quimioterapia", [soma], com_moradia, total,
                                   ["A - SP"], "SP"), "cancer", "A - SP")
    assert v["Quimioterapia: 1º destino fora"] == "B - SP: 100,0%"
    vazio = h.linhas_de_cancer("Quimioterapia", [soma], 10, 30, ["A - SP"], "SP")
    assert vazio[0][3] == "não publicado (mal preenchido)"


def test_csv_leva_ano_e_fonte():
    tabela = h.tabela_de_saida([("leitos", "SP", "Leitos de UTI", "1"),
                                ("leitos", "A - SP", "Saídas que usaram UTI", "10"),
                                ("cancer", "SP", "Radioterapia: x", "1")], 2024)
    assert list(tabela.ano) == [2024, 2024, 2024]
    assert list(tabela.fonte) == ["CNES (dezembro de 2024)",
                                  "SIH 2024 e CNES (dezembro de 2024)", "SIA 2024"]
