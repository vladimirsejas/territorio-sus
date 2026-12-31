"""Valida o adaptador DEIS contra todos os registros do ZIP oficial de 2022.

Uso: python scripts/validar_deis_2022.py
O script não grava nem imprime microdados; relata apenas contagens e hashes.
"""
from __future__ import annotations

import hashlib
import io
import zipfile
from urllib.request import Request, urlopen

import pandas as pd

from territorio_sus import AdaptadorDEISEgresos

URL = "https://repositoriodeis.minsal.cl/DatosAbiertos/EGRESOS/EGRESOS_2022.zip"
SHA256_ESPERADO = "3a7f2d211e2985b1ef85a4ca58c7cad0a7dca48098791432872f61e6b794c450"
CSV_ESPERADO = "EGRE_DATOS_ABIERTOS_2022.csv"
COLUNAS_ESPERADAS = {
    "PERTENENCIA_ESTABLECIMIENTO_SALUD", "SEXO", "GRUPO_EDAD", "ETNIA",
    "GLOSA_PAIS_ORIGEN", "COMUNA_RESIDENCIA", "GLOSA_COMUNA_RESIDENCIA",
    "REGION_RESIDENCIA", "GLOSA_REGION_RESIDENCIA", "PREVISION",
    "GLOSA_PREVISION", "ANO_EGRESO", "DIAG1", "DIAG2", "DIAS_ESTADA",
    "CONDICION_EGRESO", "GLOSA_INTERV_Q_PPAL", "GLOSA_PROCED_PPAL",
}
TOTAL_ESPERADO = 1_597_118
ANO_CONHECIDO_ESPERADO = 1_557_549
ANO_NAO_INFORMADO_ESPERADO = 39_569


def baixar() -> bytes:
    request = Request(URL, headers={"User-Agent": "territorio-sus/0.3 (DEIS real-data validation)"})
    with urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise RuntimeError(f"DEIS respondeu HTTP {response.status}.")
        return response.read()


def main() -> None:
    dados_zip = baixar()
    sha256 = hashlib.sha256(dados_zip).hexdigest()
    if sha256 != SHA256_ESPERADO:
        raise RuntimeError(
            "O ZIP oficial mudou: SHA-256 diferente. Reinspecione o esquema antes de adaptar."
        )

    adaptador = AdaptadorDEISEgresos()
    total = 0
    ano_2022 = 0
    ano_desconhecido = 0
    comuna_desconhecida = 0
    regiao_desconhecida = 0
    condicoes = set()
    grupos_etarios = set()
    sexos = set()

    with zipfile.ZipFile(io.BytesIO(dados_zip)) as archive:
        nomes_csv = [
            nome for nome in archive.namelist()
            if nome.lower().endswith(".csv")
        ]
        if nomes_csv != [CSV_ESPERADO]:
            raise RuntimeError(f"CSV inesperado no ZIP: {nomes_csv!r}")

        with archive.open(CSV_ESPERADO) as arquivo_csv:
            chunks = pd.read_csv(
                arquivo_csv,
                sep=";",
                encoding="cp1252",
                dtype=str,
                keep_default_na=False,
                chunksize=25_000,
            )
            for numero_chunk, chunk in enumerate(chunks, start=1):
                if set(chunk.columns) != COLUNAS_ESPERADAS:
                    raise RuntimeError(
                        "Esquema DEIS 2022 mudou. "
                        f"Ausentes={sorted(COLUNAS_ESPERADAS - set(chunk.columns))}; "
                        f"extras={sorted(set(chunk.columns) - COLUNAS_ESPERADAS)}"
                    )

                registros = adaptador.adaptar(chunk)
                if len(registros) != len(chunk):
                    raise AssertionError("O adaptador descartou linhas sem declarar exclusões.")

                for registro in registros:
                    if registro.event_unit != "egreso_hospitalario":
                        raise AssertionError("Unidade do evento incorreta.")
                    if registro.territory_code_system != "DPA-CHL":
                        raise AssertionError("Sistema territorial incorreto.")
                    if registro.year is None:
                        ano_desconhecido += 1
                    elif registro.year == 2022:
                        ano_2022 += 1
                    else:
                        raise AssertionError(f"Ano inesperado: {registro.year}")
                    if registro.residence_commune_id is None:
                        comuna_desconhecida += 1
                    elif len(registro.residence_commune_id) != 5:
                        raise AssertionError("Código de comuna fora do padrão DPA de cinco dígitos.")
                    if registro.residence_region_id is None:
                        regiao_desconhecida += 1
                    elif len(registro.residence_region_id) != 2:
                        raise AssertionError("Código de região fora do padrão DPA de dois dígitos.")
                    if registro.discharge_condition is not None:
                        condicoes.add(registro.discharge_condition)
                    if registro.age_group is not None:
                        grupos_etarios.add(registro.age_group)
                    if registro.sex is not None:
                        sexos.add(registro.sex)

                total += len(registros)
                print(f"chunk {numero_chunk}: {len(registros)} registros adaptados")

    if total != TOTAL_ESPERADO:
        raise AssertionError(f"Total divergente: {total} != {TOTAL_ESPERADO}")
    if ano_2022 != ANO_CONHECIDO_ESPERADO:
        raise AssertionError(f"Anos 2022 divergentes: {ano_2022}")
    if ano_desconhecido != ANO_NAO_INFORMADO_ESPERADO:
        raise AssertionError(f"Anos não informados divergentes: {ano_desconhecido}")
    if condicoes != {"1", "2"}:
        raise AssertionError(f"Domínio inesperado de CONDICION_EGRESO: {condicoes!r}")
    if len(grupos_etarios) != 12:
        raise AssertionError(f"Domínio inesperado de GRUPO_EDAD: {grupos_etarios!r}")
    if not {"HOMBRE", "MUJER"}.issubset(sexos):
        raise AssertionError(f"Domínio inesperado de SEXO: {sexos!r}")

    print("DEIS 2022 VALIDADO CONTRA DADOS REAIS")
    print("ZIP SHA-256:", sha256)
    print("Registros lidos e adaptados:", total)
    print("Ano 2022 explícito:", ano_2022)
    print("Ano não informado, preservado como None:", ano_desconhecido)
    print("Comuna de residência não informada:", comuna_desconhecida)
    print("Região de residência não informada:", regiao_desconhecida)
    print("Condições de egreso:", sorted(condicoes))
    print("Grupos etários:", sorted(grupos_etarios))
    print("Categorias de sexo:", sorted(sexos))
    print("DIAG2 preservado como causa externa; nenhum fluxo origem-destino foi criado.")


if __name__ == "__main__":
    main()
