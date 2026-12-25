"""Leitos, internações e tratamento do câncer por região de saúde.

Grava um CSV (tema;territorio;item;valor;ano;fonte) que o Mosaico SUS lê na ficha da
região. Só descrição: não há ranking de hospitais nem julgamento. Os arquivos
são lidos um de cada vez e nenhum registro individual é guardado.

Fontes no FTP do DataSUS: CNES leitos (LT), SIH (RD) e SIA, APAC de
quimioterapia (AQ) e radioterapia (AR).
"""

import ftplib

import pandas as pd

from .datasus import SERVIDOR, UFS, baixar_arquivo, nome_do_arquivo
from .dbc import descompactar, ler_colunas
from .regioes import _codigo, mapa_do_brasil

PASTA_LT = "/dissemin/publicos/CNES/200508_/Dados/LT"
PASTA_SIA = "/dissemin/publicos/SIASUS/200801_/Dados"
MINIMO_CELULA = 5   # contagens de 1 a 4 não são mostradas
MINIMO_BASE = 20    # sem percentual ou média com menos de 20 internações

# Tipo de leito: CNES (TP_LEITO) e especialidade da AIH no SIH (ESPEC).
TIPOS = (("cirúrgicos", "1", "01"), ("clínicos", "2", "03"),
         ("obstétricos", "4", "02"), ("pediátricos", "5", "07"))
# CNES CODLEITO e SIH: leitos de UTI (tabela ESP_LEIT do CNES).
UTI = ("61", "62", "63", "74", "75", "76", "77", "78", "79", "80", "81", "82", "83", "85", "86")
GRUPOS = (("Circulatórias", "I00", "I99"), ("Câncer e outras neoplasias", "C00", "D48"),
          ("Respiratórias", "J00", "J99"), ("Lesões e envenenamentos", "S00", "T98"),
          ("Gravidez, parto e puerpério", "O00", "O99"))


def baixar_de(pasta, nome):
    """Bytes de um arquivo do FTP do DataSUS; None se ele não existir (erro 550)."""
    partes = bytearray()
    try:
        with ftplib.FTP(SERVIDOR, timeout=600) as ftp:
            ftp.login()
            ftp.retrbinary(f"RETR {pasta}/{nome}", partes.extend)
    except ftplib.error_perm as erro:
        if str(erro).startswith("550"):
            return None
        raise OSError(f"Não foi possível baixar {nome} do DataSUS: {erro}") from erro
    return bytes(partes)


def _ler(bruto, colunas):
    return ler_colunas(descompactar(bruto), colunas)


def contar(n):
    """Texto de uma contagem, sem mostrar de 1 a 4."""
    n = int(n)
    return f"menos de {MINIMO_CELULA}" if 0 < n < MINIMO_CELULA else str(n)


def percentual(parte, base):
    """Texto de um percentual; "—" com base pequena ou célula de 1 a 4 (ou o resto)."""
    if base < MINIMO_BASE or 0 < parte < MINIMO_CELULA or 0 < base - parte < MINIMO_CELULA:
        return "—"
    return f"{100 * parte / base:.1f}".replace(".", ",") + "%"


def _regiao(codigos, regiao_de):
    return _codigo(codigos).map(regiao_de)


def linhas_de_leitos(leitos, regiao_de, territorios):
    """Leitos existentes e do SUS por tipo. leitos: colunas do arquivo LT."""
    dados = pd.DataFrame({
        "regiao": _regiao(leitos.CODUFMUN, regiao_de), "tipo": leitos.TP_LEITO,
        "uti": leitos.CODLEITO.str.zfill(2).isin(UTI),
        "existentes": pd.to_numeric(leitos.QT_EXIST).astype(int),
        "sus": pd.to_numeric(leitos.QT_SUS).astype(int),
    })
    saida = []
    for territorio in territorios:
        parte = dados if territorio in UFS else dados[dados.regiao == territorio]
        itens = [(f"Leitos {nome}", parte.tipo == tp) for nome, tp, _e in TIPOS]
        itens += [("Leitos de UTI", parte.uti), ("Todos os leitos", parte.tipo != "")]
        for item, selecao in itens:
            existentes = int(parte[selecao].existentes.sum())
            sus = int(parte[selecao].sus.sum())
            saida.append(("leitos", territorio, item,
                          f"{existentes} no total, {sus} do SUS"))
    return saida


def resumir_aih(rd, regiao_de):
    """Soma um arquivo RD por região de moradia, sem guardar registros."""
    moradia = _regiao(rd.MUNIC_RES, regiao_de)
    atendimento = _regiao(rd.MUNIC_MOV, regiao_de).fillna("fora do mapa")
    diag = rd.DIAG_PRINC.str[:3].str.upper()
    grupo = pd.Series("Demais", index=rd.index)
    for nome, inicio, fim in GRUPOS:
        grupo[(diag >= inicio) & (diag <= fim)] = nome
    tipo = pd.Series("outros", index=rd.index)
    for nome, _tp, espec in TIPOS:
        tipo[rd.ESPEC.str.zfill(2) == espec] = nome
    dados = pd.DataFrame({
        "regiao": moradia, "destino": atendimento, "grupo": grupo, "tipo": tipo,
        "normal": (rd.IDENT == "1").astype(int),
        "dias": pd.to_numeric(rd.DIAS_PERM).astype(int),
        "uti": (pd.to_numeric(rd.UTI_MES_TO).fillna(0) > 0).astype(int),
        "obito": (rd.MORTE == "1").astype(int),
    })
    dados = dados[dados.regiao.notna()]
    dados["n"] = 1
    for coluna in ("dias", "uti", "obito"):
        dados[coluna] *= dados.normal
    return (dados.groupby(["regiao", "destino", "grupo", "tipo"], as_index=False)
            [["n", "normal", "dias", "uti", "obito"]].sum())


def linhas_de_internacoes(aih, leitos, regiao_de, territorios, uf):
    """Temas internacoes e cuidado, a partir das somas de resumir_aih."""
    sus = pd.DataFrame({
        "regiao": _regiao(leitos.CODUFMUN, regiao_de), "tipo": leitos.TP_LEITO,
        "uti": leitos.CODLEITO.str.zfill(2).isin(UTI),
        "sus": pd.to_numeric(leitos.QT_SUS).astype(int),
    })
    saida = []
    for territorio in territorios:
        estado = territorio == uf
        parte = aih if estado else aih[aih.regiao == territorio]
        total = int(parte.n.sum())
        fora = parte[parte.destino != parte.regiao]
        saidas = int(fora.n.sum())
        saida.append(("internacoes", territorio, "Internações de moradores", contar(total)))
        saida.append(("internacoes", territorio, "Atendidas na própria região",
                      percentual(total - saidas, total)))
        if not estado:
            destinos = fora.groupby("destino").n.sum().sort_values(ascending=False)
            for posicao, (destino, n) in enumerate(destinos.head(3).items(), start=1):
                saida.append(("internacoes", territorio, f"{posicao}º destino de quem sai",
                              f"{destino}: {percentual(n, saidas)} das saídas"))
            # Saídas por tipo de leito, separando se há leito SUS desse tipo na região.
            aqui = sus[sus.regiao == territorio]
            for nome, tp, _espec in TIPOS:
                n = int(fora[fora.tipo == nome].n.sum())
                leitos_aqui = int(aqui[aqui.tipo == tp].sus.sum())
                situacao = (f"há {leitos_aqui} leitos SUS desse tipo na região" if leitos_aqui
                            else "não há leito SUS desse tipo cadastrado na região")
                saida.append(("leitos", territorio, f"Saídas em leitos {nome}",
                              f"{contar(n)}; {situacao}"))
            uti_fora = int(fora.uti.sum())
            leitos_uti = int(aqui[aqui.uti].sus.sum())
            situacao = (f"há {leitos_uti} leitos SUS de UTI na região" if leitos_uti
                        else "não há leito SUS de UTI cadastrado na região")
            saida.append(("leitos", territorio, "Saídas que usaram UTI",
                          f"{contar(uti_fora)}; {situacao}"))
        for grupo in [g[0] for g in GRUPOS] + ["Demais"]:
            do_grupo = parte[parte.grupo == grupo]
            base = int(do_grupo.normal.sum())
            media = ("—" if base < MINIMO_BASE
                     else f"{do_grupo.dias.sum() / base:.1f}".replace(".", ",") + " dias")
            saida += [
                ("cuidado", territorio, f"{grupo}: internações", contar(base)),
                ("cuidado", territorio, f"{grupo}: permanência média", media),
                ("cuidado", territorio, f"{grupo}: usaram UTI",
                 percentual(int(do_grupo.uti.sum()), base)),
                ("cuidado", territorio, f"{grupo}: óbito na internação",
                 percentual(int(do_grupo.obito.sum()), base)),
            ]
    return saida


def resumir_apac(apac, regiao_de):
    """Soma APACs por região de moradia e de atendimento, e quantas têm moradia."""
    moradia = _codigo(apac.AP_MUNPCN)
    moradia = moradia.where(~moradia.str.endswith("0000").fillna(False))
    dados = pd.DataFrame({"regiao": moradia.map(regiao_de),
                          "destino": _regiao(apac.AP_UFMUN, regiao_de).fillna("fora do mapa")})
    soma = dados.dropna(subset=["regiao"]).value_counts().rename("n").reset_index()
    return soma, int(moradia.notna().sum()), len(apac)


def linhas_de_cancer(nome, somas, preenchidas, total, territorios, uf):
    """Onde os moradores fazem quimio ou radioterapia. Vazio se a moradia não vem."""
    if not total or preenchidas / total < 0.8:
        return [("cancer", t, f"{nome}: município de moradia",
                 "não publicado (mal preenchido)") for t in territorios]
    apac = pd.concat(somas)
    saida = []
    for territorio in territorios:
        estado = territorio == uf
        parte = apac if estado else apac[apac.regiao == territorio]
        base = int(parte.n.sum())
        dentro = int(parte[parte.destino == parte.regiao].n.sum())
        saida.append(("cancer", territorio, f"{nome}: autorizações mensais (APAC)",
                      contar(base)))
        saida.append(("cancer", territorio, f"{nome}: feitas na própria região",
                      percentual(dentro, base)))
        if not estado:
            destinos = (parte[parte.destino != parte.regiao].groupby("destino").n.sum()
                        .sort_values(ascending=False))
            for posicao, (destino, n) in enumerate(destinos.head(3).items(), start=1):
                saida.append(("cancer", territorio, f"{nome}: {posicao}º destino fora",
                              f"{destino}: {percentual(n, base)}"))
    return saida


def fonte_de(tema, item, ano):
    """Fonte de uma linha do CSV. Os leitos são os de dezembro do ano."""
    if tema == "cancer":
        return f"SIA {ano}"
    if tema == "leitos":
        cnes = f"CNES (dezembro de {ano})"
        return f"SIH {ano} e {cnes}" if item.startswith("Saídas") else cnes
    return f"SIH {ano}"


def tabela_de_saida(linhas, ano):
    """DataFrame do CSV, com o ano e a fonte de cada linha."""
    return pd.DataFrame(
        [(tema, territorio, item, valor, ano, fonte_de(tema, item, ano))
         for tema, territorio, item, valor in linhas],
        columns=["tema", "territorio", "item", "valor", "ano", "fonte"])


def gerar(uf, ano, saida=None, avisar=print):
    """Gera o CSV de hospitais de um estado e ano. Devolve o caminho gravado."""
    uf = uf.upper()
    if uf not in UFS:
        raise ValueError(f"Estado desconhecido: {uf}. Use a sigla, por exemplo SP.")
    if ano < 2008:
        raise ValueError("Só há suporte para os arquivos a partir de 2008.")
    mapa = mapa_do_brasil()
    regiao_de = dict(zip(_codigo(mapa.municipio), mapa.regiao))
    territorios = sorted(set(mapa[mapa.uf == uf].regiao)) + [uf]
    aa = f"{ano % 100:02d}"

    nome = f"LT{uf}{aa}12.dbc"
    avisar(f"Baixando {nome} (leitos em dezembro)...")
    bruto = baixar_de(PASTA_LT, nome)
    if bruto is None:
        raise ValueError(f"O DataSUS não tem o arquivo {nome}.")
    leitos = _ler(bruto, ["CODUFMUN", "TP_LEITO", "CODLEITO", "QT_EXIST", "QT_SUS"])
    linhas = linhas_de_leitos(leitos, regiao_de, territorios)

    somas = []
    for mes in range(1, 13):
        nome = nome_do_arquivo(uf, ano, mes)
        avisar(f"Baixando {nome}...")
        rd = _ler(baixar_arquivo(nome), ["MUNIC_RES", "MUNIC_MOV", "DIAG_PRINC", "ESPEC",
                                         "IDENT", "DIAS_PERM", "UTI_MES_TO", "MORTE"])
        somas.append(resumir_aih(rd, regiao_de))
    aih = (pd.concat(somas).groupby(["regiao", "destino", "grupo", "tipo"], as_index=False)
           [["n", "normal", "dias", "uti", "obito"]].sum())
    aih = aih[aih.regiao.isin(territorios)]
    linhas += linhas_de_internacoes(aih, leitos, regiao_de, territorios, uf)

    for sigla, rotulo in (("AQ", "Quimioterapia"), ("AR", "Radioterapia")):
        somas, preenchidas, total = [], 0, 0
        for mes in range(1, 13):
            nome = f"{sigla}{uf}{aa}{mes:02d}.dbc"
            avisar(f"Baixando {nome}...")
            bruto = baixar_de(PASTA_SIA, nome)
            if bruto is None:
                avisar(f"O DataSUS não tem {nome}; {rotulo.lower()} fica de fora.")
                somas, total = [], 0
                break
            soma, com_moradia, n = resumir_apac(_ler(bruto, ["AP_MUNPCN", "AP_UFMUN"]),
                                                regiao_de)
            somas.append(soma[soma.regiao.isin(territorios)])
            preenchidas, total = preenchidas + com_moradia, total + n
        if somas:
            linhas += linhas_de_cancer(rotulo, somas, preenchidas, total, territorios, uf)

    saida = saida or f"hospitais_{uf}_{ano}.csv"
    tabela_de_saida(linhas, ano).to_csv(saida, sep=";", index=False, encoding="utf-8-sig")
    return saida
