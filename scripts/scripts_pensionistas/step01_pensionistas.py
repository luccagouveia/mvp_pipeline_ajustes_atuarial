from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import (
    encontrar_arquivo_mais_recente,
    load_config,
    padronizar_colunas_texto_parquet,
    resolve_path,
)


def executar():
    cfg = load_config()
    raw_dir = resolve_path(cfg["caminhos"]["raw_dir"])
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_pensionistas")
    silver_dir.mkdir(parents=True, exist_ok=True)

    arquivo_pensionistas = encontrar_arquivo_mais_recente([raw_dir / "pensionistas_*.xlsx"])
    if not arquivo_pensionistas:
        raise FileNotFoundError("Nenhum arquivo com 'pensionistas_' encontrado na pasta .raw.")

    df = pd.read_excel(arquivo_pensionistas, engine="openpyxl")
    df["DT_NASC_INSTITUIDOR"] = pd.to_datetime(df["DT_NASC_INSTITUIDOR"], errors="coerce")
    df_out = padronizar_colunas_texto_parquet(df)

    output_path = silver_dir / "step01_pensionistas.parquet"
    df_out.to_parquet(output_path, index=False)

    print(f"Arquivo processado: {arquivo_pensionistas.name}")
    print(f"Registros totais: {len(df_out)}")
    print(f"Total de colunas: {len(df_out.columns)}")
    print(f"Nomes das colunas: {df_out.columns.tolist()}")


if __name__ == "__main__":
    executar()
