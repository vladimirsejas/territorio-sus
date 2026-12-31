"""Baixa as internações (SIH/SUS, arquivos RD) direto do FTP do DataSUS."""

import ftplib
import math
import os
import time
from pathlib import Path

import pandas as pd

from .cid import ler_filtro, selecionar
from .dbc import descompactar, ler_colunas

SERVIDOR = "ftp.datasus.gov.br"
PASTA = "/dissemin/publicos/SIHSUS/200801_/Dados"

UFS = (
    "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO"
).split()


def _validar_ano_meses(ano, meses):
    """Valida ano e meses antes de iniciar qualquer operação de rede."""
    if isinstance(ano, bool) or not isinstance(ano, int) or ano < 2008:
        raise ValueError("ano deve ser um inteiro maior ou igual a 2008.")
    if meses is None:
        return list(range(1, 13))
    try:
        valores = list(meses)
    except TypeError:
        raise ValueError("meses deve ser uma sequência de inteiros de 1 a 12.") from None
    if not valores:
        return list(range(1, 13))
    if any(
        isinstance(mes, bool) or not isinstance(mes, int) or mes < 1 or mes > 12
        for mes in valores
    ):
        raise ValueError("meses deve conter somente inteiros de 1 a 12.")
    return sorted(set(valores))


def nome_do_arquivo(uf, ano, mes):
    return f"RD{uf}{ano % 100:02d}{mes:02d}.dbc"


def baixar_arquivo(nome, tentativas=3, espera=5):
    """Baixa um arquivo do SIH e devolve os bytes. Tenta de novo se a rede falhar."""
    if isinstance(tentativas, bool) or not isinstance(tentativas, int) or tentativas < 1:
        raise ValueError("tentativas deve ser um inteiro maior que zero.")
    if (
        isinstance(espera, bool)
        or not isinstance(espera, (int, float))
        or not math.isfinite(espera)
        or espera < 0
    ):
        raise ValueError("espera deve ser um número maior ou igual a zero.")
    caminho = f"{PASTA}/{nome}"
    for tentativa in range(1, tentativas + 1):
        partes = bytearray()
        try:
            with ftplib.FTP(SERVIDOR, timeout=300) as ftp:
                ftp.login()
                ftp.retrbinary(f"RETR {caminho}", partes.extend)
            return bytes(partes)
        except ftplib.error_perm as erro:
            if str(erro).startswith("550"):
                raise ValueError(f"O DataSUS não tem o arquivo {nome}.") from erro
            falha = erro
        except ftplib.all_errors as erro:
            falha = erro
        if tentativa < tentativas:
            time.sleep(espera * tentativa)
    raise OSError(f"Não foi possível baixar {nome} do DataSUS: {falha}")


def baixar_internacoes(uf, ano, meses=None, avisar=print, doencas=None):
    """Internações de um estado e ano, somadas por município de moradia e de atendimento.

    Devolve um DataFrame com MUNIC_RES, MUNIC_MOV e internacoes. O arquivo de
    cada mês é lido e descartado: nenhum registro individual é guardado.
    Se faltar algum mês, para com erro em vez de entregar um ano pela metade.

    doencas (opcional) filtra pelo diagnóstico principal, em CID-10: por
    exemplo ["I21"] ou ["I60-I69", "C50"]. Sem filtro, entram todas as
    internações.
    """
    uf = uf.upper()
    if uf not in UFS:
        raise ValueError(f"Estado desconhecido: {uf}. Use a sigla, por exemplo SP.")
    meses = _validar_ano_meses(ano, meses)

    faixas = None if doencas is None else ler_filtro(doencas)
    colunas = ["MUNIC_RES", "MUNIC_MOV"] + (["DIAG_PRINC"] if faixas else [])

    somas = []
    for mes in meses:
        nome = nome_do_arquivo(uf, ano, mes)
        avisar(f"Baixando {nome}...")
        bruto = baixar_arquivo(nome)
        avisar(f"Lendo {nome}...")
        linhas = ler_colunas(descompactar(bruto), colunas)
        if faixas:
            linhas = linhas.loc[selecionar(linhas["DIAG_PRINC"], faixas), ["MUNIC_RES", "MUNIC_MOV"]]
        somas.append(linhas.value_counts().rename("internacoes").reset_index())

    return (
        pd.concat(somas)
        .groupby(["MUNIC_RES", "MUNIC_MOV"], as_index=False)["internacoes"]
        .sum()
    )


def _ler_parcial_brasil(caminho):
    """Lê e valida checkpoint antes de confiar em estados já concluídos."""
    try:
        dados = pd.read_csv(
            caminho, dtype={"uf": str, "MUNIC_RES": str, "MUNIC_MOV": str}
        )
    except (OSError, pd.errors.ParserError, UnicodeError) as erro:
        raise ValueError(f"Arquivo parcial do Brasil inválido: {erro}") from erro

    obrigatorias = {"uf", "MUNIC_RES", "MUNIC_MOV", "internacoes"}
    if set(dados.columns) != obrigatorias:
        raise ValueError(
            "Arquivo parcial do Brasil deve conter exatamente as colunas "
            "uf, MUNIC_RES, MUNIC_MOV e internacoes."
        )
    if dados.empty:
        return dados
    if dados[["uf", "MUNIC_RES", "MUNIC_MOV"]].isna().any().any():
        raise ValueError("Arquivo parcial do Brasil contém identificação territorial vazia.")

    ufs = set(dados["uf"])
    desconhecidas = sorted(ufs - set(UFS))
    if desconhecidas:
        raise ValueError(
            "Arquivo parcial do Brasil contém UF desconhecida: "
            + ", ".join(desconhecidas) + "."
        )

    for coluna in ("MUNIC_RES", "MUNIC_MOV"):
        if dados[coluna].str.strip().eq("").any():
            raise ValueError(f"Arquivo parcial do Brasil contém {coluna} vazio.")
        dados[coluna] = dados[coluna].str.strip()

    try:
        contagens = pd.to_numeric(dados["internacoes"], errors="raise")
    except (ValueError, TypeError) as erro:
        raise ValueError("Arquivo parcial do Brasil contém contagem inválida.") from erro
    if (
        contagens.isna().any()
        or not contagens.map(lambda valor: math.isfinite(float(valor))).all()
        or (contagens < 0).any()
        or (contagens % 1 != 0).any()
    ):
        raise ValueError(
            "Arquivo parcial do Brasil contém contagem não inteira, negativa ou não finita."
        )
    dados["internacoes"] = contagens.astype("int64")

    chave = ["uf", "MUNIC_RES", "MUNIC_MOV"]
    if dados.duplicated(chave).any():
        raise ValueError("Arquivo parcial do Brasil contém linhas territoriais duplicadas.")
    return dados

def baixar_brasil(ano, meses=None, parcial=None, avisar=print, doencas=None, manter_parcial=False):
    """Internações dos 26 estados e do Distrito Federal, um de cada vez.

    Se `parcial` for informado, cada estado concluído é guardado nesse arquivo.
    Rodando de novo depois de uma falha, o programa continua de onde parou.
    O arquivo é apagado quando o país inteiro termina, a menos que
    manter_parcial seja verdadeiro (usado ao baixar vários anos seguidos).
    doencas filtra como em `baixar_internacoes`.
    """
    meses = _validar_ano_meses(ano, meses)
    parcial = Path(parcial) if parcial else None
    prontos = None
    if parcial and parcial.is_file():
        prontos = _ler_parcial_brasil(parcial)
    feitos = set() if prontos is None else set(prontos.uf)

    for numero, uf in enumerate(UFS, start=1):
        if uf in feitos:
            avisar(f"Estado {numero} de {len(UFS)}: {uf} já estava baixado.")
            continue
        avisar(f"Estado {numero} de {len(UFS)}: {uf}")
        estado = baixar_internacoes(uf, ano, meses, avisar=avisar, doencas=doencas).assign(uf=uf)
        prontos = estado if prontos is None else pd.concat([prontos, estado])
        if parcial:
            temporario = parcial.with_name(parcial.name + ".tmp")
            prontos.to_csv(temporario, index=False)
            os.replace(temporario, parcial)

    total = prontos.groupby(["MUNIC_RES", "MUNIC_MOV"], as_index=False)["internacoes"].sum()
    if parcial and not manter_parcial:
        parcial.unlink()
    return total
