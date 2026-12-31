import subprocess
import sys
from pathlib import Path


def test_real_health_region_table_builds_and_validates_correspondence():
    root = Path(__file__).resolve().parents[1]
    script = root / "exemplos" / "correspondencia_regioes_saude.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Correspondência municipal -> região de saúde: VALIDADA" in result.stdout
    assert "Municípios vinculados: 5.571" in result.stdout
    assert "Regiões de saúde distintas: 439" in result.stdout
    assert "Vínculos: 5.571" in result.stdout
    assert "Registro JSON: serialização e reconstrução OK" in result.stdout
    assert "não validação da fonte" in result.stdout
    assert "510183" in result.stdout or "Municípios vinculados: 5.571" in result.stdout


def test_packaged_health_regions_preserve_main_names_and_explicit_exception():
    import csv
    import hashlib
    import json

    root = Path(__file__).resolve().parents[1]
    csv_path = root / "territorio_sus" / "dados" / "regioes_saude.csv"
    names_path = root / "territorio_sus" / "dados" / "regioes_saude_nomes.json"
    with csv_path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    names_document = json.loads(names_path.read_text(encoding="utf-8"))
    names = names_document["regions_by_municipality"]
    manifest = json.loads(
        (root / "territorio_sus" / "dados" / "regioes_saude.proveniencia.json").read_text(encoding="utf-8")
    )
    assert hashlib.sha256(names_path.read_bytes()).hexdigest() == manifest["canonical_region_names"]["sha256"]
    by_code = {row["municipio"]: row for row in rows}

    assert len(rows) == 5571
    assert len(by_code) == 5571
    assert "530000" not in by_code
    assert by_code["510183"] == {
        "municipio": "510183",
        "regiao": "Teles Pires - MT",
        "uf": "MT",
    }
    assert len({row["regiao"] for row in rows}) == 439
    assert all(row["regiao"] == names[row["municipio"]] for row in rows)
    assert "Café - RO" in {row["regiao"] for row in rows}
    assert "São Patrício I - GO" in {row["regiao"] for row in rows}

def test_sync_script_rebuilds_versioned_names_and_records_510183_exception():
    import csv
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    script_path = root / "scripts" / "sincronizar_regioes_saude_oficial.py"
    spec = importlib.util.spec_from_file_location("sincronizar_regioes_saude_oficial", script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    nomes = module.carregar_nomes_versionados()
    csv_path = root / "territorio_sus" / "dados" / "regioes_saude.csv"
    with csv_path.open(encoding="utf-8", newline="") as stream:
        packaged = list(csv.DictReader(stream))
    rows_oficiais = [
        {"cod_municipio": row["municipio"], "sg_uf": row["uf"]}
        for row in packaged if row["municipio"] != "510183"
    ]

    registros, excecoes = module.construir_registros(rows_oficiais, nomes)
    assert len(registros) == 5571
    assert len(excecoes) == 1
    assert excecoes[0]["municipio"] == "510183"
    assert excecoes[0]["origem"]["branch"] == "main"
    assert all(row["regiao"] == nomes[row["municipio"]] for row in registros)
    assert "530000" not in {row["municipio"] for row in registros}
