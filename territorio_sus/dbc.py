"""Abre os arquivos DBC do DataSUS (um DBF compactado).

Descompactação adaptada do mosaico-sus, do mesmo autor (licença MIT).
Se o pacote opcional ``datasus-dbc`` estiver instalado, ele é usado por ser
mais rápido; o resultado é o mesmo.
"""

import struct

import numpy as np
import pandas as pd

_LITLEN = [11, 124, 8, 7, 28, 7, 188, 13, 76, 4, 10, 8, 12, 10, 12, 10, 8, 23, 8, 9, 7, 6, 7, 8,
           7, 6, 55, 8, 23, 24, 12, 11, 7, 9, 11, 12, 6, 7, 22, 5, 7, 24, 6, 11, 9, 6, 7, 22, 7,
           11, 38, 7, 9, 8, 25, 11, 8, 11, 9, 12, 8, 12, 5, 38, 5, 38, 5, 11, 7, 5, 6, 21, 6, 10,
           53, 8, 7, 24, 10, 27, 44, 253, 253, 253, 252, 252, 252, 13, 12, 45, 12, 45, 12, 61, 12,
           45, 44, 173]
_LENLEN = [2, 35, 36, 53, 38, 23]
_DISTLEN = [2, 20, 53, 230, 247, 151, 248]
_BASE = [3, 2, 4, 5, 6, 7, 8, 9, 10, 12, 16, 24, 40, 72, 136, 264]
_EXTRA = [0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8]


def _construir(rep, n):
    comprimentos = []
    for b in rep:
        repete = (b >> 4) + 1
        comp = b & 15
        comprimentos.extend([comp] * repete)
    assert len(comprimentos) == n
    count = [0] * 16
    for c in comprimentos:
        count[c] += 1
    offs = [0] * 16
    for i in range(1, 15):
        offs[i + 1] = offs[i] + count[i]
    simbolos = [0] * n
    for s, c in enumerate(comprimentos):
        if c:
            simbolos[offs[c]] = s
            offs[c] += 1
    return count, simbolos


_LIT = _construir(_LITLEN, 256)
_LEN = _construir(_LENLEN, 16)
_DIST = _construir(_DISTLEN, 64)


# Tabelas de consulta, em vez de leitura bit a bit.
def _tabela_rapida(tab):
    count, simbolos = tab
    comp_max = max(L for L in range(1, 16) if count[L])
    entradas = []
    first = index = 0
    for L in range(1, 16):
        c = count[L]
        for k in range(c):
            cod = first + k
            sym = simbolos[index + k]
            padrao = 0
            for i in range(L):
                padrao |= (((cod >> (L - 1 - i)) & 1) ^ 1) << i
            entradas.append((padrao, L, sym))
        index += c
        first = (first + c) << 1
    tamanho = 1 << comp_max
    t = [0] * tamanho
    for padrao, L, sym in entradas:
        for alto in range(1 << (comp_max - L)):
            t[padrao | (alto << L)] = (sym << 4) | L
    return t, tamanho - 1


_T_LIT, _M_LIT = _tabela_rapida(_LIT)
_T_LEN, _M_LEN = _tabela_rapida(_LEN)
_T_DIST, _M_DIST = _tabela_rapida(_DIST)


def blast(dados, pos=0):
    data = bytes(dados[pos:])
    n = len(data)
    data += bytes(16)
    if n < 2:
        raise ValueError("dados curtos")
    lit, dic = data[0], data[1]
    if lit > 1 or dic < 4 or dic > 6:
        raise ValueError("cabecalho de compactacao invalido")
    TL, ML, TN, MN, TD, MD = _T_LIT, _M_LIT, _T_LEN, _M_LEN, _T_DIST, _M_DIST
    BASE, EXTRA = _BASE, _EXTRA
    out = bytearray()
    p = 2
    buf = 0
    cnt = 0
    try:
        while True:
            while cnt < 32:
                buf |= data[p] << cnt
                p += 1
                cnt += 8
            flag = buf & 1
            buf >>= 1
            cnt -= 1
            if flag:
                e = TN[buf & MN]
                L = e & 15
                if not L:
                    raise ValueError("codigo invalido")
                buf >>= L
                cnt -= L
                s = e >> 4
                ex = EXTRA[s]
                comp = BASE[s] + (buf & ((1 << ex) - 1))
                buf >>= ex
                cnt -= ex
                if comp == 519:
                    if p - (cnt >> 3) - 1 > n:
                        raise ValueError("fluxo compactado incompleto")
                    break
                sh = 2 if comp == 2 else dic
                while cnt < 32:
                    buf |= data[p] << cnt
                    p += 1
                    cnt += 8
                e = TD[buf & MD]
                L = e & 15
                if not L:
                    raise ValueError("codigo invalido")
                buf >>= L
                cnt -= L
                dist = ((e >> 4) << sh) + (buf & ((1 << sh) - 1)) + 1
                buf >>= sh
                cnt -= sh
                tam = len(out)
                if dist > tam:
                    raise ValueError("distancia invalida")
                ini = tam - dist
                if comp <= dist:
                    out += out[ini:ini + comp]
                else:
                    out += (out[ini:] * (comp // dist + 1))[:comp]
            else:
                if lit:
                    e = TL[buf & ML]
                    L = e & 15
                    if not L:
                        raise ValueError("codigo invalido")
                    buf >>= L
                    cnt -= L
                    out.append(e >> 4)
                else:
                    out.append(buf & 255)
                    buf >>= 8
                    cnt -= 8
    except IndexError:
        raise ValueError("fluxo compactado incompleto")
    return bytes(out)


def descompactar(bruto):
    """DBC (bytes) para DBF (bytes)."""
    try:
        import datasus_dbc
    except ImportError:
        tam_cab = struct.unpack("<H", bruto[8:10])[0]
        return bruto[:tam_cab] + blast(bruto, tam_cab + 4)
    return datasus_dbc.decompress_bytes(bruto)


def campos_do_dbf(dbf):
    """Devolve (registros, tamanho do cabeçalho, tamanho do registro, campos)."""
    n_reg, tam_cab, tam_reg = struct.unpack("<IHH", dbf[4:12])
    campos, inicio, p = {}, 1, 32
    while p + 32 <= tam_cab and dbf[p] not in (0x00, 0x0D):
        nome = dbf[p : p + 11].split(b"\x00")[0].decode("latin-1")
        tamanho = dbf[p + 16]
        campos[nome] = (inicio, tamanho)
        inicio += tamanho
        p += 32
    return n_reg, tam_cab, tam_reg, campos


def ler_colunas(dbf, colunas):
    """Lê só as colunas pedidas de um DBF, como texto, sem os registros apagados."""
    n_reg, tam_cab, tam_reg, campos = campos_do_dbf(dbf)
    faltam = [c for c in colunas if c not in campos]
    if faltam:
        raise ValueError(f"O arquivo não tem as colunas {', '.join(faltam)}.")
    if len(dbf) < tam_cab + n_reg * tam_reg:
        raise ValueError("Arquivo incompleto: faltam registros.")
    tabela = np.frombuffer(
        dbf, dtype=np.uint8, count=n_reg * tam_reg, offset=tam_cab
    ).reshape(n_reg, tam_reg)
    validos = tabela[:, 0] != ord("*")
    dados = {}
    for nome in colunas:
        inicio, tamanho = campos[nome]
        fatia = np.ascontiguousarray(tabela[validos, inicio : inicio + tamanho])
        texto = fatia.view(f"S{tamanho}").ravel()
        dados[nome] = pd.Series(np.char.decode(texto, "latin-1")).str.strip()
    return pd.DataFrame(dados, columns=list(colunas))
