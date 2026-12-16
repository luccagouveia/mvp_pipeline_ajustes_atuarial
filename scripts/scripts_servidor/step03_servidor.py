from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import ajustar_dt_ing_serv_pub, load_config, resolve_path


def ajustar_datas():
    cfg = load_config()
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_servidor")
    caminho_entrada = silver_dir / "servidor_step02.parquet"
    caminho_saida = silver_dir / "servidor_step03.parquet"

    df = pd.read_parquet(caminho_entrada)
    df_out, contagens, mask_geral = ajustar_dt_ing_serv_pub(
        df,
        col_nasc="DT_NASC_SERVIDOR",
        col_ente="DT_ING_ENTE",
        campos_posteriores=["DT_ING_CARREIRA", "DT_ING_CARGO"],
        cfg=cfg,
    )

    preview = pd.DataFrame(
        {
            "ID_SERVIDOR_MATRICULA": df_out.loc[mask_geral, "ID_SERVIDOR_MATRICULA"],
            "DT_ING_ENTE": df_out.loc[mask_geral, "DT_ING_ENTE"],
            "DT_ING_SERV_PUB_ORIG": pd.to_datetime(df.loc[mask_geral, "DT_ING_SERV_PUB"], errors="coerce", dayfirst=True),
            "DT_ING_SERV_PUB": df_out.loc[mask_geral, "DT_ING_SERV_PUB"],
            "DT_ING_CARREIRA_ORIG": pd.to_datetime(df.loc[mask_geral, "DT_ING_CARREIRA"], errors="coerce", dayfirst=True),
            "DT_ING_CARREIRA": df_out.loc[mask_geral, "DT_ING_CARREIRA"],
            "DT_ING_CARGO_ORIG": pd.to_datetime(df.loc[mask_geral, "DT_ING_CARGO"], errors="coerce", dayfirst=True),
            "DT_ING_CARGO": df_out.loc[mask_geral, "DT_ING_CARGO"],
        }
    )

    print("\n🔍 Registros ajustados (até 10 linhas):")
    print(preview.head(10).to_string(index=False))

    print("\n📊 Resumo das alterações:")
    print(f"→ DT_ING_SERV_PUB ajustado em {contagens['DT_ING_SERV_PUB']} registros")
    print(f"→ DT_ING_CARREIRA ajustado em {contagens['DT_ING_CARREIRA']} registros")
    print(f"→ DT_ING_CARGO ajustado em {contagens['DT_ING_CARGO']} registros")

    df_out.to_parquet(caminho_saida, index=False)

    print(f"\n✅ Total de registros no arquivo original: {len(df)}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df_out)}")
    print(f"📁 Arquivo salvo em: {caminho_saida}")


if __name__ == "__main__":
    ajustar_datas()
