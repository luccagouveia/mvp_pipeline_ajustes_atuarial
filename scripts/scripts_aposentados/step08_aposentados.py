from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import exportar_para_excel, load_config, resolve_path


def exportar():
    cfg = load_config()
    input_parquet_path = resolve_path(
        cfg["caminhos"]["silver_dir"], ".silver_aposentados", "step07_aposentados.parquet"
    )
    output_excel_path = resolve_path(cfg["validacao"]["aposentados"]["arquivo_gold"])
    exportar_para_excel(
        input_parquet_path,
        output_excel_path,
        colunas_auxiliares=["IDADE_ORIGINAL", "IDADE_AJUSTADA"],
    )


if __name__ == "__main__":
    exportar()
