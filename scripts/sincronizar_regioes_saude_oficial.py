"""Baixa e reconstrói a tabela territorial a partir do recurso oficial do MS.

Uso: python scripts/sincronizar_regioes_saude_oficial.py
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_DESTINO = ROOT / "territorio_sus" / "dados" / "regioes_saude.csv"
MANIFESTO = ROOT / "territorio_sus" / "dados" / "regioes_saude.proveniencia.json"
URL = "https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/dbgeral/macroregiao_de_saude_csv.zip"
RESOURCE_URL = (
    "https://dadosabertos.saude.gov.br/dataset/macrorregiao-de-saude/"
    "resource/3bd28e64-0a82-44d9-8de1-4894634f2b6a"
)
RESOURCE_ID = "3bd28e64-0a82-44d9-8de1-4894634f2b6a"
ATUALIZACAO_RECURSO = "2026-12-03"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def rotulo_regiao(nome: str, uf: str) -> str:
    """Apresentação legível; a grafia oficial permanece registrada no manifesto."""
    rotulo = nome.strip().lower().title()
    conectivos = {"E", "De", "Da", "Do", "Das", "Dos"}
    partes = rotulo.split()
    for indice in range(1, len(partes)):
        if partes[indice] in conectivos:
            partes[indice] = partes[indice].lower()
    return " ".join(partes) + f" - {uf}"


def baixar_fonte() -> bytes:
    request = urllib.request.Request(
        URL, headers={"User-Agent": "territorio-sus/0.3 official-source-audit"}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        if response.status != 200:
            raise RuntimeError(f"Fonte oficial respondeu HTTP {response.status}.")
        return response.read()


def main() -> None:
    archive_bytes = baixar_fonte()
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        arquivos = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if arquivos != ["macroregiao_de_saude.csv"]:
            raise ValueError(f"Conteúdo inesperado no ZIP oficial: {arquivos!r}")
        csv_original = archive.read(arquivos[0])

    texto = csv_original.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(texto), delimiter=";")
    colunas = set(reader.fieldnames or ())
    obrigatorias = {
        "sg_uf", "cod_regiao_de_saude", "regiao_de_saude",
        "cod_municipio", "no_municipio",
    }
    if not obrigatorias.issubset(colunas):
        raise ValueError(
            "Esquema oficial mudou; colunas ausentes: "
            + ", ".join(sorted(obrigatorias - colunas))
        )

    rows = list(reader)
    if not rows:
        raise ValueError("A fonte oficial não contém registros.")
    codigos = [row["cod_municipio"].strip() for row in rows]
    if any(not re.fullmatch(r"\d{6}", code) for code in codigos):
        raise ValueError("A fonte oficial contém código municipal fora do padrão de seis dígitos.")
    if len(codigos) != len(set(codigos)):
        raise ValueError("A fonte oficial contém códigos municipais duplicados.")
    ufs = {row["sg_uf"].strip() for row in rows}
    regioes = {
        (row["sg_uf"].strip(), row["cod_regiao_de_saude"].strip())
        for row in rows
    }
    if len(ufs) != 27 or len(regioes) != 439:
        raise ValueError(
            f"Composição inesperada: {len(codigos)} municípios, "
            f"{len(ufs)} UFs e {len(regioes)} regiões."
        )
    if any(not row["regiao_de_saude"].strip() for row in rows):
        raise ValueError("A fonte oficial contém região sem nome.")

    output = io.StringIO(newline="")
    writer = csv.DictWriter(
        output, fieldnames=("municipio", "regiao", "uf"), lineterminator="\n"
    )
    writer.writeheader()
    for row in sorted(rows, key=lambda item: item["cod_municipio"].strip()):
        uf = row["sg_uf"].strip()
        writer.writerow({
            "municipio": row["cod_municipio"].strip(),
            "regiao": rotulo_regiao(row["regiao_de_saude"], uf),
            "uf": uf,
        })
    output_bytes = output.getvalue().encode("utf-8")
    CSV_DESTINO.write_bytes(output_bytes)

    source_archive_hash = sha256(archive_bytes)
    retrieved_at = datetime.now(timezone.utc).isoformat()
    if MANIFESTO.exists():
        try:
            anterior = json.loads(MANIFESTO.read_text(encoding="utf-8"))
            if anterior.get("source_archive", {}).get("sha256") == source_archive_hash:
                retrieved_at = anterior.get("retrieved_at", retrieved_at)
        except (OSError, ValueError, TypeError):
            pass

    manifesto = {
        "schema_version": 1,
        "dataset": "Macrorregião e Região de Saúde",
        "publisher": "Ministério da Saúde — DGIP/Secretaria-Executiva",
        "portal": "Portal de Dados Abertos do SUS",
        "resource_id": RESOURCE_ID,
        "resource_url": RESOURCE_URL,
        "download_url": URL,
        "resource_last_updated": ATUALIZACAO_RECURSO,
        "retrieved_at": retrieved_at,
        "source_archive": {
            "filename": "macroregiao_de_saude_csv.zip",
            "sha256": source_archive_hash,
        },
        "source_csv": {
            "filename": arquivos[0],
            "sha256": sha256(csv_original),
            "encoding": "UTF-8",
            "delimiter": ";",
            "rows": len(rows),
            "columns": reader.fieldnames,
        },
        "packaged_csv": {
            "filename": "regioes_saude.csv",
            "sha256": sha256(output_bytes),
            "rows": len(rows),
            "municipalities": len(codigos),
            "states": len(ufs),
            "health_regions": len(regioes),
            "columns": ["municipio", "regiao", "uf"],
        },
        "transformation": {
            "municipio": "cod_municipio",
            "uf": "sg_uf",
            "regiao": "regiao_de_saude + ' - ' + sg_uf; apresentação em title case com conectivos minúsculos",
            "sort": "ordem crescente de cod_municipio",
        },
        "limitations": [
            "A tabela representa a composição publicada no recurso oficial na data de download.",
            "Não atribuir vigência histórica fora do que a fonte oficial documenta.",
            "A população IBGE 2022 e os códigos de macrorregião não são incluídos no CSV simplificado.",
        ],
    }
    MANIFESTO.write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"FONTE OFICIAL VALIDADA: {len(codigos)} municípios, "
        f"{len(ufs)} UFs, {len(regioes)} regiões."
    )
    print("SHA256 ZIP:", manifesto["source_archive"]["sha256"])
    print("SHA256 CSV FONTE:", manifesto["source_csv"]["sha256"])
    print("SHA256 CSV EMPACOTADO:", manifesto["packaged_csv"]["sha256"])
    print("ARQUIVOS GERADOS:", CSV_DESTINO, MANIFESTO)


if __name__ == "__main__":
    main()
