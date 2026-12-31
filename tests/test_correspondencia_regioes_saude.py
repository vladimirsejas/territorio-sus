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
