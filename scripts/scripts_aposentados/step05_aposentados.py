from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import load_config, resolve_path


def ajustar_valores():
    cfg = load_config()
    sal_minimo = float(cfg["parametros_financeiros"]["salario_minimo"])
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_aposentados")
    input_path = silver_dir / "step04_aposentados.parquet"
    output_path = silver_dir / "step05_aposentados.parquet"

    df = pd.read_parquet(input_path)
    total_original = len(df)

    df["VL_APOSENTADORIA"] = pd.to_numeric(df["VL_APOSENTADORIA"], errors="coerce")
    df["VL_TETO_ESPECIFICO"] = pd.to_numeric(df["VL_TETO_ESPECIFICO"], errors="coerce")

    mask_menor_minimo = df["VL_APOSENTADORIA"].isna() | (df["VL_APOSENTADORIA"] < sal_minimo)
    ajustes_menor_minimo = int(mask_menor_minimo.sum())
    df.loc[mask_menor_minimo, "VL_APOSENTADORIA"] = sal_minimo

    mask_maior_teto = df["VL_APOSENTADORIA"] > df["VL_TETO_ESPECIFICO"]
    ajustes_maior_teto = int(mask_maior_teto.sum())
    df.loc[mask_maior_teto, "VL_APOSENTADORIA"] = df.loc[mask_maior_teto, "VL_TETO_ESPECIFICO"]

    df.to_parquet(output_path, index=False)

    total_ajustados = ajustes_menor_minimo + ajustes_maior_teto
    print("Ajustes em VL_APOSENTADORIA:")
    print(f" - Menores que SAL_MINIMO ou nulos: {ajustes_menor_minimo}")
    print(f" - Maiores que VL_TETO_ESPECIFICO: {ajustes_maior_teto}")
    print(f"\n📊 Total de registros ajustados: {total_ajustados}")
    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {output_path}")


if __name__ == "__main__":
    ajustar_valores()
