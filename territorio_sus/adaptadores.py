"""Adaptadores mínimos entre resultados nacionais e contratos comuns."""

import pandas as pd

from .contratos import Fluxo


def adaptar_fluxos_sih(tabela, ano, territorial_version="regioes_saude.csv"):
    """Converte a saída agregada do SIH em fluxos do contrato comum.

    Espera MUNIC_RES, MUNIC_MOV e, opcionalmente, internacoes. Sem a coluna
    internacoes, cada linha é tratada como um evento. A unidade é AIH, não
    pessoa única.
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
        residencia = str(linha["MUNIC_RES"]).strip()
        atendimento = str(linha["MUNIC_MOV"]).strip()
        if not residencia or residencia.lower() in {"nan", "none", "<na>"}:
            raise ValueError(f"MUNIC_RES vazio na posição {posicao}.")
        if not atendimento or atendimento.lower() in {"nan", "none", "<na>"}:
            raise ValueError(f"MUNIC_MOV vazio na posição {posicao}.")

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
