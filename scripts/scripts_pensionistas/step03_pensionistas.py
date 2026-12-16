from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import load_config, resolve_path


def classificar_fundo():
    cfg = load_config()
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_pensionistas")
    caminho_entrada = silver_dir / "step02_pensionistas.parquet"
    caminho_saida = silver_dir / "step03_pensionistas.parquet"

    df = pd.read_parquet(caminho_entrada)
    total_original = len(df)

    df["DT_NASC_INSTITUIDOR"] = pd.to_datetime(df["DT_NASC_INSTITUIDOR"], errors="coerce")
    data_corte_nascimento = pd.to_datetime(
        cfg["parametros_atuariais"]["dt_corte_nascimento_fundo"], dayfirst=True
    )

    contagem_antes = df["CO_TIPO_FUNDO"].value_counts().to_dict()

    mask_ajuste = (df["DT_NASC_INSTITUIDOR"] < data_corte_nascimento) & (df["CO_TIPO_FUNDO"] == 2)
    df.loc[mask_ajuste, "CO_TIPO_FUNDO"] = 1

    contagem_depois = df["CO_TIPO_FUNDO"].value_counts().to_dict()

    print("\nContagem por tipo de fundo:")
    print("Antes dos ajustes:")
    print(f"FUNPREV (1): {contagem_antes.get(1, 0)}")
    print(f"FUNFIN  (2): {contagem_antes.get(2, 0)}")

    print("\nApós os ajustes:")
    print(f"FUNPREV (1): {contagem_depois.get(1, 0)}")
    print(f"FUNFIN  (2): {contagem_depois.get(2, 0)}")

    df.to_parquet(caminho_saida, index=False)

    print(f"\n🔧 Total de registros ajustados: {int(mask_ajuste.sum())}")
    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo com classificação de fundos salvo em: {caminho_saida}")


if __name__ == "__main__":
    classificar_fundo()
