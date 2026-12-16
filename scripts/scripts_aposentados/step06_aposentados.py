from pathlib import Path
import sys

import numpy as np
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import load_config, resolve_path


def ajustar_contribuicao():
    cfg = load_config()
    sal_minimo = float(cfg["parametros_financeiros"]["salario_minimo"])
    aliquota = float(cfg["parametros_financeiros"]["aliquota_contribuicao"])
    tol = float(cfg["parametros_financeiros"]["tolerancia_financeira"])

    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_aposentados")
    input_path = silver_dir / "step05_aposentados.parquet"
    output_path = silver_dir / "step06_aposentados.parquet"

    df = pd.read_parquet(input_path)
    total_original = len(df)

    df["VL_APOSENTADORIA"] = pd.to_numeric(df["VL_APOSENTADORIA"], errors="coerce")
    df["VL_CONTRIBUICAO"] = pd.to_numeric(df["VL_CONTRIBUICAO"], errors="coerce")

    base_excedente = (df["VL_APOSENTADORIA"] - sal_minimo).clip(lower=0)
    contrib_calc = np.round(base_excedente * aliquota, 2)

    ajustes = df["VL_CONTRIBUICAO"].isna() | ((df["VL_CONTRIBUICAO"] - contrib_calc).abs() > tol)
    quantidade_ajustes = int(ajustes.sum())

    df.loc[ajustes, "VL_CONTRIBUICAO"] = contrib_calc[ajustes]
    df.to_parquet(output_path, index=False)

    print(f"Quantidade de registros ajustados em VL_CONTRIBUICAO: {quantidade_ajustes}")
    print("\nVisualização das 10 primeiras linhas após os ajustes:")
    print(df[["ID_APOSENTADO_MATRICULA", "VL_APOSENTADORIA", "VL_CONTRIBUICAO"]].head(10))
    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {output_path}")


if __name__ == "__main__":
    ajustar_contribuicao()
