from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common.runner import executar_pipeline

STEPS_PENSIONISTAS = [
    "step01_pensionistas.py",
    "step02_pensionistas.py",
    "step03_pensionistas.py",
    "step04_pensionistas.py",
    "step05_pensionistas.py",
    "step06_pensionistas.py",
    "step07_pensionistas.py",
    "step08_pensionistas.py",
    "step09_pensionistas.py",
]


def main() -> int:
    ok = executar_pipeline(
        nome_pipeline="pensionistas",
        scripts_dir="scripts/scripts_pensionistas",
        steps=STEPS_PENSIONISTAS,
        log_filename="integrador_pensionistas.log",
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
