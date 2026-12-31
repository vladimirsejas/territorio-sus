"""Valida o adaptador DEIS com amostras reais e audita o arquivo oficial completo.

Uso: python scripts/validar_deis_2022.py
O CSV inteiro é percorrido em chunks; só amostras limitadas são materializadas
como objetos. Nenhum microdado é gravado ou impresso.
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
REGIAO_NAO_INFORMADA_ESPERADA = 39_569
TAMANHO_AMOSTRA = 1_000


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

    total = 0
    anos = 0
    anos_nao_informados = 0
    regioes_nao_informadas = 0
    dom_sexo = set()
    dom_idade = set()
    dom_condicao = set()
    amostra_ano = []
    amostra_ano_desconhecido = []
    total_amostra_ano = 0
    total_amostra_ano_desconhecido = 0

    with zipfile.ZipFile(io.BytesIO(dados_zip)) as archive:
        nomes_csv = [nome for nome in archive.namelist() if nome.lower().endswith(".csv")]
        if nomes_csv != [CSV_ESPERADO]:
            raise RuntimeError(f"CSV inesperado no ZIP: {nomes_csv!r}")

        with archive.open(CSV_ESPERADO) as arquivo_csv:
            chunks = pd.read_csv(
                arquivo_csv, sep=";", encoding="cp1252", dtype=str,
                keep_default_na=False, chunksize=50_000,
            )
            for numero_chunk, chunk in enumerate(chunks, start=1):
                colunas = set(chunk.columns)
                if colunas != COLUNAS_ESPERADAS:
                    raise RuntimeError(
                        "Esquema DEIS 2022 mudou. "
                        f"Ausentes={sorted(COLUNAS_ESPERADAS - colunas)}; "
                        f"extras={sorted(colunas - COLUNAS_ESPERADAS)}"
                    )

                total += len(chunk)
                ano_2022 = chunk["ANO_EGRESO"].eq("2022")
                ano_asterisco = chunk["ANO_EGRESO"].eq("*")
                regiao_asterisco = chunk["REGION_RESIDENCIA"].eq("*")
                anos += int(ano_2022.sum())
                anos_nao_informados += int(ano_asterisco.sum())
                regioes_nao_informadas += int(regiao_asterisco.sum())

                if not chunk["COMUNA_RESIDENCIA"].str.fullmatch(r"\d{5}").all():
                    raise AssertionError("Código de comuna inválido no arquivo oficial.")
                if not chunk["REGION_RESIDENCIA"].str.fullmatch(r"(?:\d{2}|\*)").all():
                    raise AssertionError("Código de região inválido no arquivo oficial.")
                if not chunk["ANO_EGRESO"].isin({"2022", "*"}).all():
                    raise AssertionError("ANO_EGRESO contém valor não documentado.")
                if not chunk["CONDICION_EGRESO"].isin({"1", "2"}).all():
                    raise AssertionError("CONDICION_EGRESO contém código não documentado.")

                dom_sexo.update(chunk["SEXO"].unique())
                dom_idade.update(chunk["GRUPO_EDAD"].unique())
                dom_condicao.update(chunk["CONDICION_EGRESO"].unique())

                if total_amostra_ano < TAMANHO_AMOSTRA:
                    faltam = TAMANHO_AMOSTRA - total_amostra_ano
                    parte = chunk.loc[ano_2022].head(faltam)
                    if not parte.empty:
                        amostra_ano.append(parte)
                        total_amostra_ano += len(parte)
                if total_amostra_ano_desconhecido < TAMANHO_AMOSTRA:
                    faltam = TAMANHO_AMOSTRA - total_amostra_ano_desconhecido
                    parte = chunk.loc[ano_asterisco].head(faltam)
                    if not parte.empty:
                        amostra_ano_desconhecido.append(parte)
                        total_amostra_ano_desconhecido += len(parte)

                print(f"chunk {numero_chunk}: {len(chunk)} linhas verificadas")

    if total != TOTAL_ESPERADO:
        raise AssertionError(f"Total divergente: {total} != {TOTAL_ESPERADO}")
    if anos != ANO_CONHECIDO_ESPERADO:
        raise AssertionError(f"Anos 2022 divergentes: {anos}")
    if anos_nao_informados != ANO_NAO_INFORMADO_ESPERADO:
        raise AssertionError(f"Anos não informados divergentes: {anos_nao_informados}")
    if regioes_nao_informadas != REGIAO_NAO_INFORMADA_ESPERADA:
        raise AssertionError(f"Regiões não informadas divergentes: {regioes_nao_informadas}")
    if dom_condicao != {"1", "2"}:
        raise AssertionError(f"Domínio inesperado de CONDICION_EGRESO: {dom_condicao!r}")
    if len(dom_idade) != 12:
        raise AssertionError(f"Domínio inesperado de GRUPO_EDAD: {dom_idade!r}")
    if not {"HOMBRE", "MUJER"}.issubset(dom_sexo):
        raise AssertionError(f"Domínio inesperado de SEXO: {dom_sexo!r}")

    amostra = pd.concat(amostra_ano + amostra_ano_desconhecido, ignore_index=True)
    registros = AdaptadorDEISEgresos().adaptar(amostra)
    if len(registros) != len(amostra):
        raise AssertionError("O adaptador descartou registros da amostra real.")
    conhecidos = [registro for registro in registros if registro.year == 2022]
    desconhecidos = [registro for registro in registros if registro.year is None]
    if len(conhecidos) != TAMANHO_AMOSTRA or len(desconhecidos) != TAMANHO_AMOSTRA:
        raise AssertionError(
            "Amostra real divergente: "
            f"conhecidos={len(conhecidos)}, desconhecidos={len(desconhecidos)}, "
            f"total={len(registros)}."
        )
    if any(registro.residence_commune_id is None for registro in registros):
        raise AssertionError("A amostra real contém comuna sem código.")
    if any(registro.event_unit != "egreso_hospitalario" for registro in registros):
        raise AssertionError("Unidade do evento incorreta.")
    if any(registro.territory_code_system != "DPA-CHL" for registro in registros):
        raise AssertionError("Sistema territorial incorreto.")
    valores_diag2 = amostra["DIAG2"].tolist()
    if any(
        registro.external_cause_diagnosis != (
            valor.strip() if valor.strip() not in {"", "*"} else None
        )
        for registro, valor in zip(registros, valores_diag2)
    ):
        raise AssertionError("DIAG2 não foi preservado sem alteração no campo de causa externa.")

    print("DEIS 2022 VALIDADO COM DADOS REAIS")
    print("ZIP SHA-256:", sha256)
    print("Linhas totais percorridas:", total)
    print("Ano 2022 explícito:", anos)
    print("Ano não informado, preservado como None:", anos_nao_informados)
    print("Região não informada:", regioes_nao_informadas)
    print("Amostra real adaptada:", len(registros), "(1.000 com ano e 1.000 sem ano)")
    print("Domínio de condição de egreso:", sorted(dom_condicao))
    print("Grupos etários:", sorted(dom_idade))
    print("Categorias de sexo:", sorted(dom_sexo))
    print("DIAG2 preservado como causa externa; nenhum fluxo origem-destino foi criado.")


if __name__ == "__main__":
    main()
