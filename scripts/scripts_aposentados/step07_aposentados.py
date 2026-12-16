from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import ajustar_poder_por_orgao, load_config, resolve_path


def ajustar_gerais():
    cfg = load_config()
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_aposentados")
    input_path = silver_dir / "step06_aposentados.parquet"
    output_path = silver_dir / "step07_aposentados.parquet"

    df = pd.read_parquet(input_path)
    total_original = len(df)

    df, stats = ajustar_poder_por_orgao(df, cfg)

    tipo_apos_num = pd.to_numeric(df["CO_TIPO_APOSENTADORIA"], errors="coerce")
    cond_apos_num = pd.to_numeric(df["CO_CONDICAO_APOSENTADO"], errors="coerce")

    cond_vazio = tipo_apos_num.isna()
    cond_invalido = cond_vazio & (cond_apos_num == 2)
    cond_outros = cond_vazio & (cond_apos_num != 2)

    tipo_apos_num.loc[cond_invalido] = 4
    tipo_apos_num.loc[cond_outros] = 2
    df["CO_TIPO_APOSENTADORIA"] = tipo_apos_num.astype("Int64")

    est_civil_num = pd.to_numeric(df["CO_EST_CIVIL_APOSENTADO"], errors="coerce")
    ajustes_est_civil = int(est_civil_num.isna().sum())
    df["CO_EST_CIVIL_APOSENTADO"] = est_civil_num.fillna(1).astype("Int64")

    df.to_parquet(output_path, index=False)

    print("Ajustes realizados:")
    print(" - CO_PODER ajustado:")
    print(f"    - TCM (5): {stats['poder_tcm']}")
    print(f"    - Câmara (2): {stats['poder_camara']}")
    print(f"    - Demais (1): {stats['poder_demais']}")
    print(" - CO_TIPO_PODER ajustado:")
    print(f"    - Prefeitura, Câmara e TCM (1): {stats['tipo_1']}")
    print(f"    - Demais (2): {stats['tipo_2']}")
    print(" - CO_TIPO_APOSENTADORIA ajustado:")
    print(f"    - Condição 2 (Inválido) -> 4: {int(cond_invalido.sum())}")
    print(f"    - Demais -> 2: {int(cond_outros.sum())}")
    print(f" - CO_EST_CIVIL_APOSENTADO preenchido (1 - Solteiro): {ajustes_est_civil}")
    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {output_path}")


if __name__ == "__main__":
    ajustar_gerais()
