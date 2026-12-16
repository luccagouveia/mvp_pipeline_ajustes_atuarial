from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import classificar_tipo_fundo, load_config, resolve_path


def classificar_fundo():
    cfg = load_config()
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_servidor")
    caminho_entrada = silver_dir / "servidor_step03.parquet"
    caminho_saida = silver_dir / "servidor_step04.parquet"

    df = pd.read_parquet(caminho_entrada)
    total_original = len(df)

    df_out, contagem_antes, contagem_depois, _ = classificar_tipo_fundo(
        df,
        col_nasc="DT_NASC_SERVIDOR",
        col_ente="DT_ING_ENTE",
        cfg=cfg,
        preservar_se_nulo=False,
    )

    print("\nContagem por tipo de fundo:")
    print("Antes dos ajustes:")
    print(f"FUNPREV (1): {contagem_antes.get(1, 0)}")
    print(f"FUNFIN  (2): {contagem_antes.get(2, 0)}")

    print("\nApós os ajustes:")
    print(f"FUNPREV (1): {contagem_depois.get(1, 0)}")
    print(f"FUNFIN  (2): {contagem_depois.get(2, 0)}")

    df_out.to_parquet(caminho_saida, index=False)

    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df_out)}")
    print(f"📁 Arquivo com classificação de fundos salvo em: {caminho_saida}")


if __name__ == "__main__":
    classificar_fundo()
