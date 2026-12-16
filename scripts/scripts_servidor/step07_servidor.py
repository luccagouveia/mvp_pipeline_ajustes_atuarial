from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import ajustar_poder_por_orgao, load_config, resolve_path


def ajustar_gerais():
    cfg = load_config()
    max_meses_rgps = int(cfg["parametros_atuariais"]["max_meses_rgps"])
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_servidor")
    input_path = silver_dir / "servidor_step06.parquet"
    output_path = silver_dir / "servidor_step07.parquet"

    df = pd.read_parquet(input_path)
    total_original = len(df)

    df["CO_CRITERIO_ELEGIBILIDADE"] = pd.to_numeric(
        df["CO_CRITERIO_ELEGIBILIDADE"], errors="coerce"
    ).astype("Int64")

    ajustes_criterio = int(df["CO_CRITERIO_ELEGIBILIDADE"].isna().sum())
    df["CO_CRITERIO_ELEGIBILIDADE"] = df["CO_CRITERIO_ELEGIBILIDADE"].fillna(1)

    df, stats = ajustar_poder_por_orgao(df, cfg)

    df["NU_TEMPO_RGPS"] = pd.to_numeric(df["NU_TEMPO_RGPS"], errors="coerce")
    ajustes_rgps = int((df["NU_TEMPO_RGPS"] > max_meses_rgps).sum())
    df.loc[df["NU_TEMPO_RGPS"] > max_meses_rgps, "NU_TEMPO_RGPS"] = max_meses_rgps

    df.to_parquet(output_path, index=False)

    print("Ajustes realizados:")
    print(f" - CO_CRITERIO_ELEGIBILIDADE preenchido com '1': {ajustes_criterio}")
    print(" - CO_PODER ajustado:")
    print(f"    - TCM (5): {stats['poder_tcm']}")
    print(f"    - Câmara (2): {stats['poder_camara']}")
    print(f"    - Demais (1): {stats['poder_demais']}")
    print(" - CO_TIPO_PODER ajustado:")
    print(f"    - Prefeitura, Câmara e TCM (1): {stats['tipo_1']}")
    print(f"    - Demais (2): {stats['tipo_2']}")
    print(f" - NU_TEMPO_RGPS limitado a {max_meses_rgps}: {ajustes_rgps}")
    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {output_path}")


if __name__ == "__main__":
    ajustar_gerais()
