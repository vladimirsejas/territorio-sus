"""Baixa as internações (SIH/SUS, arquivos RD) direto do FTP do DataSUS."""

import ftplib
import time

import pandas as pd

from .dbc import descompactar, ler_colunas

SERVIDOR = "ftp.datasus.gov.br"
PASTA = "/dissemin/publicos/SIHSUS/200801_/Dados"

UFS = (
    "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO"
).split()


def nome_do_arquivo(uf, ano, mes):
    return f"RD{uf}{ano % 100:02d}{mes:02d}.dbc"


def baixar_arquivo(nome, tentativas=3, espera=5):
    """Baixa um arquivo do SIH e devolve os bytes. Tenta de novo se a rede falhar."""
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


def baixar_internacoes(uf, ano, meses=None, avisar=print):
    """Internações de um estado e ano, somadas por município de moradia e de atendimento.

    Devolve um DataFrame com MUNIC_RES, MUNIC_MOV e internacoes. O arquivo de
    cada mês é lido e descartado: nenhum registro individual é guardado.
    Se faltar algum mês, para com erro em vez de entregar um ano pela metade.
    """
    uf = uf.upper()
    if uf not in UFS:
        raise ValueError(f"Estado desconhecido: {uf}. Use a sigla, por exemplo SP.")
    if ano < 2008:
        raise ValueError("Só há suporte para os arquivos a partir de 2008.")
    meses = sorted(set(meses or range(1, 13)))
    if any(m < 1 or m > 12 for m in meses):
        raise ValueError("Os meses vão de 1 a 12.")

    somas = []
    for mes in meses:
        nome = nome_do_arquivo(uf, ano, mes)
        avisar(f"Baixando {nome}...")
        bruto = baixar_arquivo(nome)
        avisar(f"Lendo {nome}...")
        linhas = ler_colunas(descompactar(bruto), ["MUNIC_RES", "MUNIC_MOV"])
        somas.append(linhas.value_counts().rename("internacoes").reset_index())

    return (
        pd.concat(somas)
        .groupby(["MUNIC_RES", "MUNIC_MOV"], as_index=False)["internacoes"]
        .sum()
    )
