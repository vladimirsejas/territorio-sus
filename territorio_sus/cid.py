"""Filtro por doença: CID-10 no diagnóstico principal (DIAG_PRINC) da internação."""

import re

_CODIGO = re.compile(r"[A-Z][0-9]{2}[0-9]?")


def _codigo(texto):
    codigo = texto.strip().upper().replace(".", "")
    if not _CODIGO.fullmatch(codigo):
        raise ValueError(
            f"Código CID-10 inválido: {texto!r}. Exemplos: I21, I21.9, I60-I69."
        )
    return codigo


def ler_filtro(textos):
    """Converte ["I21", "I60-I69", "C50,C53"] em uma lista de (início, fim).

    Um código sozinho vale para ele e todas as suas subcategorias (I21 inclui
    I219). Uma faixa inclui os dois extremos e o que está entre eles.
    """
    if isinstance(textos, str):
        textos = [textos]
    faixas = []
    for texto in textos:
        for parte in texto.split(","):
            if not parte.strip():
                continue
            inicio, traco, fim = parte.partition("-")
            inicio = _codigo(inicio)
            fim = _codigo(fim) if traco else inicio
            if fim < inicio:
                raise ValueError(f"Faixa CID-10 invertida: {parte.strip()}.")
            faixas.append((inicio, fim))
    if not faixas:
        raise ValueError("Informe pelo menos um código CID-10.")
    return faixas


def nome_do_filtro(faixas):
    """Texto curto do filtro, usado no nome dos arquivos."""
    return "_".join(a if a == b else f"{a}-{b}" for a, b in faixas)


def selecionar(diagnosticos, faixas):
    """Série booleana: quais diagnósticos (texto) estão em alguma das faixas."""
    codigos = (
        diagnosticos.astype("string").str.strip().str.upper().str.replace(".", "", regex=False)
    ).fillna("")
    marcados = codigos.str.len() < 0  # tudo falso, com o mesmo índice
    for inicio, fim in faixas:
        # Compara o começo do código no tamanho de cada extremo: I219 está em I20-I25.
        marcados |= (codigos.str.slice(0, len(inicio)) >= inicio) & (
            codigos.str.slice(0, len(fim)) <= fim
        )
    return marcados.astype(bool)
