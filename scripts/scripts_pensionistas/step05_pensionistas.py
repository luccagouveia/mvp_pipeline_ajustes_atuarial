from pathlib import Path
import sys

import numpy as np
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import load_config, resolve_path


def executar():
    cfg = load_config()
    tol = float(cfg["parametros_financeiros"]["tolerancia_financeira"])

    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_pensionistas")
    caminho_entrada = silver_dir / "step04_pensionistas.parquet"
    caminho_saida = silver_dir / "step05_pensionistas.parquet"

    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    df = pd.read_parquet(caminho_entrada)
    total_entrada = len(df)

    df["VL_BENEF_PENSAO"] = pd.to_numeric(df["VL_BENEF_PENSAO"], errors="coerce").fillna(0.0)
    df["VL_TOT_PENSAO"] = pd.to_numeric(df["VL_TOT_PENSAO"], errors="coerce").fillna(0.0)
    df["VL_PCT_QUOTA"] = pd.to_numeric(df["VL_PCT_QUOTA"], errors="coerce")
    quota_orig = df["VL_PCT_QUOTA"].copy()

    quota_calc = np.where(
        df["VL_TOT_PENSAO"] > 0,
        np.round((df["VL_BENEF_PENSAO"] / df["VL_TOT_PENSAO"]) * 100.0, 2),
        0.0,
    )

    soma_quota_inst = df.groupby("ID_INSTITUIDOR_MATRICULA")["VL_PCT_QUOTA"].transform("sum")
    tem_quota_incompativel = (
        (
            df["VL_PCT_QUOTA"].isna()
            | (df["VL_PCT_QUOTA"] <= 0)
            | ((df["VL_PCT_QUOTA"] - quota_calc).abs() > tol)
        )
        .groupby(df["ID_INSTITUIDOR_MATRICULA"])
        .transform("any")
    )

    mask_recalcular = tem_quota_incompativel | ((soma_quota_inst - 100.0).abs() > tol)
    df.loc[mask_recalcular, "VL_PCT_QUOTA"] = quota_calc[mask_recalcular]

    if mask_recalcular.any():
        sub = df.loc[mask_recalcular]
        soma_nova = sub.groupby("ID_INSTITUIDOR_MATRICULA")["VL_PCT_QUOTA"].transform("sum")
        diff = (100.0 - soma_nova).round(2)
        primeiros = ~sub["ID_INSTITUIDOR_MATRICULA"].duplicated(keep="first")
        idx_primeiro = sub.index[primeiros]
        df.loc[idx_primeiro, "VL_PCT_QUOTA"] = (
            df.loc[idx_primeiro, "VL_PCT_QUOTA"] + diff.loc[idx_primeiro]
        ).round(2)

    mask_ajuste = df["VL_PCT_QUOTA"].fillna(-1) != quota_orig.fillna(-1)
    ajustes_realizados = int(mask_ajuste.sum())

    print("🔍 Registros ajustados em VL_PCT_QUOTA (até 10 linhas):")
    print(
        df.loc[
            mask_ajuste,
            [
                "ID_INSTITUIDOR_MATRICULA",
                "ID_PENSIONISTA_MATRICULA",
                "VL_BENEF_PENSAO",
                "VL_TOT_PENSAO",
                "VL_PCT_QUOTA",
            ],
        ].head(10)
    )

    df.to_parquet(caminho_saida, index=False)

    print(f"\nTotal de registros de entrada: {total_entrada}")
    print(f"Total de registros de saída: {len(df)}")
    print(f"Registros ajustados em VL_PCT_QUOTA: {ajustes_realizados}")
    print(f"Arquivo salvo em: {caminho_saida}")


if __name__ == "__main__":
    executar()
