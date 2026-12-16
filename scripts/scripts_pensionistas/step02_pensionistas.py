from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import load_config, resolve_path


def executar():
    cfg = load_config()
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_pensionistas")
    caminho_entrada = silver_dir / "step01_pensionistas.parquet"
    caminho_saida = silver_dir / "step02_pensionistas.parquet"

    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    print(f"Processando arquivo: {caminho_entrada.name}")

    df = pd.read_parquet(caminho_entrada)
    total_original = len(df)

    df["DT_INICIO_PENSAO"] = pd.to_datetime(df["DT_INICIO_PENSAO"], errors="coerce")
    df["DT_NASC_PENSIONISTA"] = pd.to_datetime(df["DT_NASC_PENSIONISTA"], errors="coerce")

    df_ajustado = df.copy()
    mask_data_invalida = df_ajustado["DT_INICIO_PENSAO"] < df_ajustado["DT_NASC_PENSIONISTA"]
    df_ajustado.loc[mask_data_invalida, "DT_INICIO_PENSAO"] = df_ajustado.loc[
        mask_data_invalida, "DT_NASC_PENSIONISTA"
    ]

    df_ajustado.to_parquet(caminho_saida, index=False)

    print(f"Total de registros no arquivo original: {total_original}")
    print(f"Total de registros no arquivo ajustado: {len(df_ajustado)}")
    print(
        f"Registros ajustados (DT_INICIO_PENSAO < DT_NASC_PENSIONISTA): {int(mask_data_invalida.sum())}"
    )
    print(f"Arquivo salvo em: {caminho_saida}")

    df_verificacao = pd.DataFrame(
        {
            "DT_NASC_PENSIONISTA": df.loc[mask_data_invalida, "DT_NASC_PENSIONISTA"],
            "DT_INICIO_PENSAO_ORIGINAL": df.loc[mask_data_invalida, "DT_INICIO_PENSAO"],
            "DT_INICIO_PENSAO_AJUSTADO": df_ajustado.loc[mask_data_invalida, "DT_INICIO_PENSAO"],
        }
    )

    print("\n🔍 Registros ajustados (até 10 linhas):")
    print(df_verificacao.head(10))


if __name__ == "__main__":
    executar()
