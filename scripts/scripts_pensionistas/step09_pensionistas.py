from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import imprimir_relatorio_validacao, load_config, resolve_path, validar_base_final


def validar():
    cfg = load_config()
    file_path = resolve_path(cfg["validacao"]["pensionistas"]["arquivo_gold"])
    if not file_path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {file_path}")

    df = pd.read_excel(file_path, engine="openpyxl")
    relatorio = validar_base_final(df, "pensionistas", cfg)
    imprimir_relatorio_validacao(relatorio, file_path.name)

    if not relatorio["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    validar()
