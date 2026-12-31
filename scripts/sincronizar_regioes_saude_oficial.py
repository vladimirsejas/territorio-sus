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
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_DESTINO = ROOT / "territorio_sus" / "dados" / "regioes_saude.csv"
MANIFESTO = ROOT / "territorio_sus" / "dados" / "regioes_saude.proveniencia.json"
NOMES_VERSIONADOS = ROOT / "territorio_sus" / "dados" / "regioes_saude_nomes.json"
URL = "https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/dbgeral/macroregiao_de_saude_csv.zip"
RESOURCE_URL = (
    "https://dadosabertos.saude.gov.br/dataset/macrorregiao-de-saude/"
    "resource/3bd28e64-0a82-44d9-8de1-4894634f2b6a"
)
RESOURCE_ID = "3bd28e64-0a82-44d9-8de1-4894634f2b6a"
MUNICIPIO_COMPLEMENTAR = "510183"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def carregar_nomes_versionados() -> dict[str, str]:
    documento = json.loads(NOMES_VERSIONADOS.read_text(encoding="utf-8"))
    if documento.get("schema_version") != 1:
        raise ValueError("Versão desconhecida do arquivo versionado de nomes regionais.")
    nomes = documento.get("regions_by_municipality")
    if not isinstance(nomes, dict) or len(nomes) != 5571:
        raise ValueError("Arquivo versionado de nomes deve conter 5.571 municípios.")
    if "530000" in nomes or nomes.get(MUNICIPIO_COMPLEMENTAR) != "Teles Pires - MT":
        raise ValueError("Arquivo versionado contém composição territorial inesperada.")
    if len(set(nomes.values())) != 439:
        raise ValueError("Arquivo versionado deve conter exatamente 439 nomes de regiões.")
    return nomes


def construir_registros(rows, nomes):
    codigos = [row["cod_municipio"].strip() for row in rows]
    if "530000" in codigos:
        raise ValueError("Código 530000 não pode ser incorporado à tabela territorial.")
    if any(not re.fullmatch(r"\d{6}", code) for code in codigos):
        raise ValueError("A fonte oficial contém código municipal fora do padrão de seis dígitos.")
    if len(codigos) != len(set(codigos)):
        raise ValueError("A fonte oficial contém códigos municipais duplicados.")
    desconhecidos = sorted(set(codigos) - set(nomes))
    if desconhecidos:
        raise ValueError("Municípios sem nome regional versionado: " + ", ".join(desconhecidos))
    esperados_sem_complemento = set(nomes) - {MUNICIPIO_COMPLEMENTAR}
    if set(codigos) not in (esperados_sem_complemento, set(nomes)):
        faltantes = sorted(set(nomes) - set(codigos))
        raise ValueError(
            "Composição municipal oficial divergente do arquivo versionado; ausentes: "
            + ", ".join(faltantes)
        )
    registros = [{"municipio": code, "regiao": nomes[code], "uf": row["sg_uf"].strip()}
                 for code, row in zip(codigos, rows)]
    presentes = set(codigos)
    excecoes = []
    if MUNICIPIO_COMPLEMENTAR not in presentes:
        documento = json.loads(NOMES_VERSIONADOS.read_text(encoding="utf-8"))
        registros.append({"municipio": MUNICIPIO_COMPLEMENTAR,
                          "regiao": nomes[MUNICIPIO_COMPLEMENTAR], "uf": "MT"})
        excecoes.append({
            "municipio": MUNICIPIO_COMPLEMENTAR,
            "municipio_nome": "Boa Esperança do Norte",
            "regiao": nomes[MUNICIPIO_COMPLEMENTAR], "uf": "MT",
            "tipo": "complemento_explicito", "origem": documento["source"],
            "justificativa": ("Município presente na tabela territorial da branch main e "
                              "ausente na extração oficial atual do Ministério da Saúde."),
        })
    if "530000" in presentes:
        raise ValueError("Código 530000 não pode ser incorporado à tabela territorial.")
    registros.sort(key=lambda item: item["municipio"])
    if len(registros) != 5571 or len({item["municipio"] for item in registros}) != 5571:
        raise ValueError("Composição final deve conter 5.571 municípios únicos.")
    if len({item["regiao"] for item in registros}) != 439:
        raise ValueError("Composição final deve conter exatamente 439 regiões.")
    if len({item["uf"] for item in registros}) != 27:
        raise ValueError("Composição final deve conter 27 UFs.")
    return registros, excecoes

def baixar_fonte() -> bytes:
    request = urllib.request.Request(
        URL, headers={"User-Agent": "territorio-sus/0.3 official-source-audit"}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        if response.status != 200:
            raise RuntimeError(f"Fonte oficial respondeu HTTP {response.status}.")
        return response.read()


def main() -> None:
    nomes = carregar_nomes_versionados()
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

    registros, excecoes = construir_registros(rows, nomes)
    output = io.StringIO(newline="")
    writer = csv.DictWriter(
        output, fieldnames=("municipio", "regiao", "uf"), lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(registros)
    output_bytes = output.getvalue().encode("utf-8")
    CSV_DESTINO.write_bytes(output_bytes)

    source_archive_hash = sha256(archive_bytes)
    retrieved_at = datetime.now(timezone.utc).isoformat()
    anterior = {}
    if MANIFESTO.exists():
        try:
            anterior = json.loads(MANIFESTO.read_text(encoding="utf-8"))
            if anterior.get("source_archive", {}).get("sha256") == source_archive_hash:
                retrieved_at = anterior.get("retrieved_at", retrieved_at)
        except (OSError, ValueError, TypeError):
            anterior = {}

    manifesto = {
        "schema_version": 1,
        "dataset": "Macrorregião e Região de Saúde",
        "publisher": "Ministério da Saúde — DGIP/Secretaria-Executiva",
        "portal": "Portal de Dados Abertos do SUS",
        "resource_id": RESOURCE_ID,
        "resource_url": RESOURCE_URL,
        "download_url": URL,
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
            "rows": len(registros),
            "municipalities": len(registros),
            "states": len({item["uf"] for item in registros}),
            "health_regions": len({item["regiao"] for item in registros}),
            "columns": ["municipio", "regiao", "uf"],
        },
        "canonical_region_names": {
            "filename": NOMES_VERSIONADOS.name,
            "sha256": sha256(NOMES_VERSIONADOS.read_bytes()),
            "source": json.loads(NOMES_VERSIONADOS.read_text(encoding="utf-8"))["source"],
        },
        "exceptions": excecoes,
        "transformation": {
            "municipio": "cod_municipio; complemento explícito 510183 quando ausente na fonte",
            "uf": "sg_uf; MT para o complemento 510183",
            "regiao": "nome canônico versionado por código municipal, recuperado da tabela main",
            "sort": "ordem crescente de cod_municipio",
        },
        "limitations": [
            "A extração oficial é a fonte primária dos municípios e da composição das regiões.",
            "Os nomes das regiões são preservados da tabela versionada da branch main.",
            "510183 (Boa Esperança do Norte, MT) é complemento explícito proveniente da tabela main, não da fonte do Ministério da Saúde.",
            "530000 não é incluído.",
            "Não atribuir vigência histórica fora do que as fontes documentam.",
            "A população IBGE 2022 e os códigos de macrorregião não são incluídos no CSV simplificado.",
        ],
    }
    if anterior.get("source_archive", {}).get("sha256") == source_archive_hash:
        if "resource_last_updated" in anterior:
            manifesto["resource_last_updated"] = anterior["resource_last_updated"]
    MANIFESTO.write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"FONTE VALIDADA: {len(registros)} municípios, "
        f"{len({item['uf'] for item in registros})} UFs, "
        f"{len({item['regiao'] for item in registros})} regiões."
    )
    print("SHA256 ZIP:", manifesto["source_archive"]["sha256"])
    print("SHA256 CSV FONTE:", manifesto["source_csv"]["sha256"])
    print("SHA256 CSV EMPACOTADO:", manifesto["packaged_csv"]["sha256"])
    print("EXCEÇÕES:", len(excecoes))
    print("ARQUIVOS GERADOS:", CSV_DESTINO, MANIFESTO)


if __name__ == "__main__":
    main()
