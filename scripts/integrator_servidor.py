from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common.runner import executar_pipeline

STEPS_SERVIDOR = [
    "step01_servidor.py",
    "step02_servidor.py",
    "step03_servidor.py",
    "step04_servidor.py",
    "step05_servidor.py",
    "step06_servidor.py",
    "step07_servidor.py",
    "step08_servidor.py",
    "step09_servidor.py",
]


def main() -> int:
    ok = executar_pipeline(
        nome_pipeline="servidor",
        scripts_dir="scripts/scripts_servidor",
        steps=STEPS_SERVIDOR,
        log_filename="integrador_servidor.log",
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
