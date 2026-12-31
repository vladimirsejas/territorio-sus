"""Smoke test do wheel em ambiente virtual isolado e fora do repositório."""

from pathlib import Path
import os
import subprocess
import sys
import tempfile
import venv

wheel_dir = Path("dist").resolve()
wheels = sorted(wheel_dir.glob("territorio_sus-*.whl"))
if len(wheels) != 1:
    raise SystemExit(f"Esperado exatamente um wheel em {wheel_dir}; encontrados: {len(wheels)}")

with tempfile.TemporaryDirectory(prefix="territorio-sus-wheel-") as temporary:
    root = Path(temporary)
    environment = root / "venv"
    venv.EnvBuilder(with_pip=True).create(environment)
    python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    pip = [str(python), "-m", "pip"]

    subprocess.run(pip + ["install", str(wheels[0])], check=True)
    smoke = (
        "import importlib.resources as r; "
        "import territorio_sus; "
        "from territorio_sus import adaptar_fluxos_sih, AdaptadorNacional, AdaptadorSIH, criar_resultado_comparacao, avaliar_regioes, mapa_do_brasil, listar_capacidades; "
        "assert callable(adaptar_fluxos_sih) and callable(avaliar_regioes) and callable(mapa_do_brasil) and callable(criar_resultado_comparacao); "
        "assert listar_capacidades('BR'); assert isinstance(AdaptadorSIH(), AdaptadorNacional); "
        "assert r.files('territorio_sus').joinpath('dados/regioes_saude.csv').is_file(); "
        "print('import, APIs públicas, capacidades e CSV territorial: OK')"
    )
    subprocess.run([str(python), "-c", smoke], cwd=root, check=True)
    subprocess.run(
        [str(python), "-m", "territorio_sus", "capacidades", "--pais", "BR"],
        cwd=root,
        check=True,
    )
    executable = root / ("venv/Scripts/territorio-sus.exe" if os.name == "nt" else "venv/bin/territorio-sus")
    subprocess.run([str(executable), "capacidades", "--pais", "BR"], cwd=root, check=True)

print("wheel instalado e validado em ambiente isolado.")
