from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import load_config, resolve_path


def executar():
    cfg = load_config()
    sal_minimo = float(cfg["parametros_financeiros"]["salario_minimo"])
    aliquota = float(cfg["parametros_financeiros"]["aliquota_contribuicao"])
    tol = float(cfg["parametros_financeiros"]["tolerancia_financeira"])

    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_pensionistas")
    caminho_entrada = silver_dir / "step05_pensionistas.parquet"
    caminho_saida = silver_dir / "step06_pensionistas.parquet"

    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    df = pd.read_parquet(caminho_entrada)
    total_registros = len(df)

    df["VL_TOT_PENSAO"] = pd.to_numeric(df["VL_TOT_PENSAO"], errors="coerce")
    df["VL_PCT_QUOTA"] = pd.to_numeric(df["VL_PCT_QUOTA"], errors="coerce").fillna(0)
    df["VL_CONTRIBUICAO"] = pd.to_numeric(df.get("VL_CONTRIBUICAO"), errors="coerce")

    df["QUOTA_PROPORCAO"] = df["VL_PCT_QUOTA"] / 100
    base_excedente = (df["VL_TOT_PENSAO"] - sal_minimo).clip(lower=0)
    df["VL_CONTRIBUICAO_CALCULADA"] = (base_excedente * df["QUOTA_PROPORCAO"] * aliquota).round(2)

    mask_ajuste = df["VL_CONTRIBUICAO"].isna() | (
        (df["VL_CONTRIBUICAO"] - df["VL_CONTRIBUICAO_CALCULADA"]).abs() > tol
    )
    qtd_ajustes = int(mask_ajuste.sum())

    df.loc[mask_ajuste, "VL_CONTRIBUICAO"] = df.loc[mask_ajuste, "VL_CONTRIBUICAO_CALCULADA"]
    df.loc[df["VL_TOT_PENSAO"] <= sal_minimo, "VL_CONTRIBUICAO"] = 0
    df["VL_CONTRIBUICAO"] = df["VL_CONTRIBUICAO"].fillna(0)

    df.drop(columns=["VL_CONTRIBUICAO_CALCULADA", "QUOTA_PROPORCAO"], inplace=True)
    df.to_parquet(caminho_saida, index=False)

    print(f"✅ Total de registros processados: {total_registros}")
    print(f"✅ Registros ajustados: {qtd_ajustes}")
    print(f"📁 Arquivo salvo em: {caminho_saida}")
    print(
        f"✅ Regra aplicada: {int(aliquota * 100)}% sobre excedente (R$ {sal_minimo:.2f}) proporcional à quota"
    )


if __name__ == "__main__":
    executar()
