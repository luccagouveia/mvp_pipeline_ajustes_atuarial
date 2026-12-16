from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common.runner import executar_pipeline

STEPS_APOSENTADOS = [
    "step01_aposentados.py",
    "step02_aposentados.py",
    "step03_aposentados.py",
    "step04_aposentados.py",
    "step05_aposentados.py",
    "step06_aposentados.py",
    "step07_aposentados.py",
    "step08_aposentados.py",
    "step09_aposentados.py",
]


def main() -> int:
    ok = executar_pipeline(
        nome_pipeline="aposentados",
        scripts_dir="scripts/scripts_aposentados",
        steps=STEPS_APOSENTADOS,
        log_filename="integrador_aposentados.log",
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
