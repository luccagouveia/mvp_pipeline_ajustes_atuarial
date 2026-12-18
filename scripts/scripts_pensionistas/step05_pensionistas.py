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

    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_pensionistas")
    caminho_entrada = silver_dir / "step04_pensionistas.parquet"
    caminho_saida = silver_dir / "step05_pensionistas.parquet"

    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    df = pd.read_parquet(caminho_entrada)
    total_entrada = len(df)

    benef = pd.to_numeric(df["VL_BENEF_PENSAO"], errors="coerce").fillna(0.0)
    tot = pd.to_numeric(df["VL_TOT_PENSAO"], errors="coerce").fillna(0.0)
    quota = pd.to_numeric(df["VL_PCT_QUOTA"], errors="coerce")

    # Gatilho: calcular VL_PCT_QUOTA exclusivamente onde estiver vazia (§ 2º Art. 40 Dec. 61.150/2022)
    mask_quota_vazia = quota.isna()
    quota_calc = np.where(tot > 0, np.round((benef / tot) * 100.0, 2), 0.0)
    quota.loc[mask_quota_vazia] = quota_calc[mask_quota_vazia]

    df["VL_PCT_QUOTA"] = quota.round(2)
    ajustes_realizados = int(mask_quota_vazia.sum())

    print("🔍 Registros ajustados em VL_PCT_QUOTA vazia (até 10 linhas):")
    print(
        df.loc[
            mask_quota_vazia,
            [
                "ID_INSTITUIDOR_MATRICULA",
                "ID_PENSIONISTA_MATRICULA",
                "VL_BENEF_PENSAO",
                "VL_TOT_PENSAO",
                "VL_PCT_QUOTA",
            ],
        ].head(10).to_string(index=False)
    )

    df.to_parquet(caminho_saida, index=False)

    print(f"\nTotal de registros de entrada: {total_entrada}")
    print(f"Total de registros de saída: {len(df)}")
    print(f"Registros ajustados em VL_PCT_QUOTA: {ajustes_realizados}")
    print(f"Arquivo salvo em: {caminho_saida}")


if __name__ == "__main__":
    executar()

