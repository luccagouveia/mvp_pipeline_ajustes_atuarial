from pathlib import Path
import sys

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import (
    encontrar_arquivo_mais_recente,
    load_config,
    padronizar_colunas_texto_parquet,
    resolve_path,
)


def executar():
    cfg = load_config()
    raw_dir = resolve_path(cfg["caminhos"]["raw_dir"])
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_servidor")
    gold_dir = resolve_path(cfg["caminhos"]["gold_dir"])

    gold_dir.mkdir(parents=True, exist_ok=True)
    silver_dir.mkdir(parents=True, exist_ok=True)

    arquivo_servidor = encontrar_arquivo_mais_recente(
        [raw_dir / "servidor_*.xlsx", raw_dir / "servidores_*.xlsx"]
    )
    if not arquivo_servidor:
        raise FileNotFoundError(
            "Nenhum arquivo com 'servidor_' ou 'servidores_' encontrado na pasta .raw."
        )

    df = pd.read_excel(arquivo_servidor, engine="openpyxl")

    filtro_comissionados = (
        df["VL_BASE_CALCULO"].isna()
        & df["VL_CONTRIBUICAO"].isna()
        & (df["CO_TIPO_VINCULO"] == 4)
    )

    df_comissionados = df[filtro_comissionados].copy()
    df_comissionados.to_excel(gold_dir / "servidor_cargo_comissao.xlsx", index=False)

    df_restante = padronizar_colunas_texto_parquet(df[~filtro_comissionados])
    output_parquet = silver_dir / "servidor_step01.parquet"
    df_restante.to_parquet(output_parquet, index=False)

    print(f"Arquivo processado: {arquivo_servidor.name}")
    print(f"Registros totais: {len(df)}")
    print(f"Registros comissionados extraídos: {len(df_comissionados)}")
    print(f"Registros restantes salvos em Parquet: {len(df_restante)}")


if __name__ == "__main__":
    executar()
