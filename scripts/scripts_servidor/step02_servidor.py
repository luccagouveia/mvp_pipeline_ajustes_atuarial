from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import ajustar_dt_ing_ente, load_config, resolve_path


def executar():
    cfg = load_config()
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_servidor")
    caminho_entrada = silver_dir / "servidor_step01.parquet"
    caminho_saida = silver_dir / "servidor_step02.parquet"

    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    print(f"Processando arquivo: {caminho_entrada.name}")

    df = pd.read_parquet(caminho_entrada)
    total_original = len(df)

    df_ajustado, mask_ajuste, _ = ajustar_dt_ing_ente(df, "DT_NASC_SERVIDOR", cfg)
    df_ajustado.to_parquet(caminho_saida, index=False)

    print(f"Total de registros no arquivo original: {total_original}")
    print(f"Total de registros no arquivo ajustado: {len(df_ajustado)}")
    print(f"Registros ajustados (nulo ou idade < 18): {int(mask_ajuste.sum())}")
    print(f"Arquivo salvo em: {caminho_saida}")

    df_verificacao = pd.DataFrame(
        {
            "DT_NASC_SERVIDOR": df_ajustado.loc[mask_ajuste, "DT_NASC_SERVIDOR"],
            "DT_ING_ENTE_ORIGINAL": pd.to_datetime(df.loc[mask_ajuste, "DT_ING_ENTE"], errors="coerce"),
            "IDADE_ORIGINAL": df_ajustado.loc[mask_ajuste, "IDADE_ORIGINAL"],
            "DT_ING_ENTE_AJUSTADO": df_ajustado.loc[mask_ajuste, "DT_ING_ENTE"],
            "IDADE_AJUSTADA": df_ajustado.loc[mask_ajuste, "IDADE_AJUSTADA"],
        }
    )

    print("\n🔍 Registros ajustados (até 10 linhas):")
    print(df_verificacao.head(10))


if __name__ == "__main__":
    executar()
