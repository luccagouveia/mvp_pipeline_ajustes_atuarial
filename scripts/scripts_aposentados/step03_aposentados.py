from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import ajustar_dt_ing_serv_pub, load_config, resolve_path, resolver_coluna_ingresso


def ajustar_dt_ing_serv_pub_aposentados():
    cfg = load_config()
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_aposentados")
    caminho_entrada = silver_dir / "step02_aposentados.parquet"
    caminho_saida = silver_dir / "step03_aposentados.parquet"

    df = pd.read_parquet(caminho_entrada)
    col_ente = resolver_coluna_ingresso(df)

    df_out, contagens, mask_alterado = ajustar_dt_ing_serv_pub(
        df,
        col_nasc="DT_NASC_APOSENTADO",
        col_ente=col_ente,
        campos_posteriores=[],
        cfg=cfg,
    )

    preview = pd.DataFrame(
        {
            "ID_APOSENTADO_MATRICULA": df_out.loc[mask_alterado, "ID_APOSENTADO_MATRICULA"],
            col_ente: df_out.loc[mask_alterado, col_ente],
            "DT_NASC_APOSENTADO": df_out.loc[mask_alterado, "DT_NASC_APOSENTADO"],
            "DT_ING_SERV_PUB_ORIG": pd.to_datetime(
                df.loc[mask_alterado, "DT_ING_SERV_PUB"], errors="coerce", dayfirst=True
            ),
            "DT_ING_SERV_PUB": df_out.loc[mask_alterado, "DT_ING_SERV_PUB"],
        }
    )

    print("\n🔍 Registros ajustados (até 10 linhas):")
    print(preview.head(10).to_string(index=False))

    print("\n📊 Resumo das alterações:")
    print(f"→ DT_ING_SERV_PUB ajustado em {contagens['DT_ING_SERV_PUB']} registros")

    df_out.to_parquet(caminho_saida, index=False)

    print(f"\n✅ Total de registros no arquivo original: {len(df)}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df_out)}")
    print(f"📁 Arquivo salvo em: {caminho_saida}")


if __name__ == "__main__":
    ajustar_dt_ing_serv_pub_aposentados()
