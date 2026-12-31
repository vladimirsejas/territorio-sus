"""Adaptadores mínimos entre resultados nacionais e contratos comuns."""

import pandas as pd

from .contratos import Fluxo


def _codigo_municipio(valor, coluna, posicao):
    """Normaliza códigos SIH numéricos sem manter o sufixo decimal .0."""
    if pd.isna(valor):
        raise ValueError(f"{coluna} vazio na posição {posicao}.")
    codigo = str(valor).strip()
    if codigo.lower() in {"", "nan", "none", "<na>"}:
        raise ValueError(f"{coluna} vazio na posição {posicao}.")
    if codigo.endswith(".0") and codigo[:-2].isdigit():
        codigo = codigo[:-2]
    if not codigo.isdigit() or len(codigo) not in (6, 7):
        raise ValueError(
            f"{coluna} inválido na posição {posicao}: esperado código SIH de 6 ou 7 dígitos."
        )
    return codigo[:6]


def adaptar_fluxos_sih(tabela, ano, territorial_version="regioes_saude.csv"):
    """Converte a saída agregada do SIH em fluxos do contrato comum.

    Espera MUNIC_RES, MUNIC_MOV e, opcionalmente, internacoes. Sem a coluna
    internacoes, cada linha é tratada como um evento. A unidade é AIH, não
    pessoa única. Códigos municipais seguem a convenção de 6 dígitos do SIH;
    o sétimo dígito, quando presente, é descartado.
    """
    obrigatorias = {"MUNIC_RES", "MUNIC_MOV"}
    faltam = obrigatorias - set(tabela.columns)
    if faltam:
        raise ValueError("Tabela SIH sem as colunas: " + ", ".join(sorted(faltam)))

    if isinstance(ano, bool) or not isinstance(ano, int) or not 1 <= ano <= 9999:
        raise ValueError("ano deve ser um inteiro válido.")

    quantidade = tabela["internacoes"] if "internacoes" in tabela else None
    resultado = []
    for posicao, (_, linha) in enumerate(tabela.iterrows()):
        residencia = _codigo_municipio(linha["MUNIC_RES"], "MUNIC_RES", posicao)
        atendimento = _codigo_municipio(linha["MUNIC_MOV"], "MUNIC_MOV", posicao)

        valor = 1 if quantidade is None else quantidade.iloc[posicao]
        if pd.isna(valor) or isinstance(valor, bool):
            raise ValueError(f"Contagem inválida na posição {posicao}.")
        try:
            numero = int(valor)
        except (TypeError, ValueError, OverflowError):
            raise ValueError(f"Contagem inválida na posição {posicao}.") from None
        if numero != valor or numero < 0:
            raise ValueError(f"Contagem inválida na posição {posicao}.")
        resultado.append(
            Fluxo(
                country_code="BR",
                residence_territory_id=residencia,
                service_territory_id=atendimento,
                period=str(ano),
                event_type="internacao",
                event_unit="AIH",
                count=numero,
                source="SIH/SUS",
                territorial_version=territorial_version,
            )
        )
    return tuple(resultado)
