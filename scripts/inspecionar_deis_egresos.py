"""Inspeciona o arquivo DEIS 2022 publicado no catálogo oficial, sem exibir microdados.

Uso: python scripts/inspecionar_deis_egresos.py
"""
from __future__ import annotations

import csv
import hashlib
import io
from collections import Counter
import zipfile
from urllib.request import Request, urlopen

from openpyxl import load_workbook

URL = "https://repositoriodeis.minsal.cl/DatosAbiertos/EGRESOS/EGRESOS_2022.zip"


def baixar() -> bytes:
    request = Request(URL, headers={"User-Agent": "territorio-sus/0.3 (DEIS schema audit)"})
    with urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise RuntimeError(f"DEIS respondeu HTTP {response.status}.")
        return response.read()


def inspecionar_csv(nome: str, conteudo: bytes) -> None:
    texto = None
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            texto = conteudo.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if texto is None:
        raise ValueError(f"Não foi possível decodificar {nome}.")
    amostra = texto[:8192]
    try:
        dialect = csv.Sniffer().sniff(amostra, delimiters=";,|\t")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ";"
    reader = csv.reader(io.StringIO(texto), delimiter=delimiter)
    header = next(reader, None)
    if not header:
        raise ValueError(f"Arquivo vazio: {nome}")
    rows = 0
    fields = (
        "PERTENENCIA_ESTABLECIMIENTO_SALUD", "SEXO", "GRUPO_EDAD", "ETNIA",
        "GLOSA_PAIS_ORIGEN", "COMUNA_RESIDENCIA", "REGION_RESIDENCIA",
        "PREVISION", "ANO_EGRESO", "DIAS_ESTADA", "CONDICION_EGRESO",
    )
    positions = {field: header.index(field) for field in fields if field in header}
    domains = {field: set() for field in positions}
    frequencies = {field: Counter() for field in positions}
    missing = {field: 0 for field in positions}
    for row in reader:
        rows += 1
        for field, index in positions.items():
            value = row[index].strip() if index < len(row) else ""
            if not value:
                missing[field] += 1
            else:
                frequencies[field][value] += 1
                if len(domains[field]) < 100:
                    domains[field].add(value)
    print(f"CSV: {nome}")
    print(f"  encoding={encoding!r} delimiter={delimiter!r} rows={rows}")
    print("  columns=" + repr(header))
    for field in fields:
        if field in domains:
            values = sorted(domains[field])
            print(f"  domain {field}: n={len(values)} missing={missing[field]} values={values!r}")
            print(f"  frequencies {field}: {frequencies[field].most_common(20)!r}")


def main() -> None:
    archive_bytes = baixar()
    print(f"HTTP 200; bytes={len(archive_bytes)}")
    print("SHA256=" + hashlib.sha256(archive_bytes).hexdigest())
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        members = [item for item in archive.infolist() if not item.is_dir()]
        print("MEMBERS:")
        for item in members:
            print(f"  {item.filename} ({item.file_size} bytes)")
        dicionarios = [
            item for item in members if item.filename.lower().endswith(".xlsx")
        ]
        for item in dicionarios:
            workbook = load_workbook(io.BytesIO(archive.read(item)), read_only=True, data_only=True)
            print(f"DICIONARIO: {item.filename}; sheets={workbook.sheetnames!r}")
            for sheet in workbook.worksheets:
                print(f"  SHEET {sheet.title!r}; dimensions={sheet.max_row}x{sheet.max_column}")
                limite = sheet.max_row if sheet.title == "Hoja1" else min(sheet.max_row, 5)
                for row in sheet.iter_rows(min_row=1, max_row=limite, values_only=True):
                    values = tuple(value for value in row if value is not None)
                    if values:
                        print("   ", repr(values))
            workbook.close()

        tabulares = [
            item for item in members
            if item.filename.lower().endswith((".csv", ".txt"))
        ]
        for item in tabulares:
            inspecionar_csv(item.filename, archive.read(item))
        if not tabulares:
            raise RuntimeError(
                "O ZIP não contém CSV/TXT. Inspecionar manualmente os formatos listados."
            )


if __name__ == "__main__":
    main()
