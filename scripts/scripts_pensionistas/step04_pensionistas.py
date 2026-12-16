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
    sal_minimo = float(cfg["parametros_financeiros"]["salario_minimo"])
    teto_executivo = float(cfg["parametros_financeiros"]["teto_executivo"])
    tol = float(cfg["parametros_financeiros"]["tolerancia_financeira"])

    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_pensionistas")
    caminho_entrada = silver_dir / "step03_pensionistas.parquet"
    caminho_saida = silver_dir / "step04_pensionistas.parquet"

    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    df = pd.read_parquet(caminho_entrada)
    total_entrada = len(df)
    df_ajustado = df.copy()

    df_ajustado["VL_TETO_ESPECIFICO"] = pd.to_numeric(
        df_ajustado["VL_TETO_ESPECIFICO"], errors="coerce"
    )
    mask_teto_nulo = df_ajustado["VL_TETO_ESPECIFICO"].isna() & (
        pd.to_numeric(df_ajustado["CO_PODER"], errors="coerce") == 1
    )
    df_ajustado.loc[mask_teto_nulo, "VL_TETO_ESPECIFICO"] = teto_executivo
    df_ajustado["VL_TETO_ESPECIFICO"] = (
        df_ajustado.groupby("ID_INSTITUIDOR_MATRICULA")["VL_TETO_ESPECIFICO"]
        .transform("max")
        .fillna(teto_executivo)
    )
    qtd_teto_ajustado = int(mask_teto_nulo.sum())

    df_ajustado["VL_BENEF_PENSAO"] = pd.to_numeric(
        df_ajustado["VL_BENEF_PENSAO"], errors="coerce"
    ).fillna(0.0)
    df_ajustado["VL_TOT_PENSAO"] = pd.to_numeric(
        df_ajustado["VL_TOT_PENSAO"], errors="coerce"
    ).fillna(0.0)

    vl_benef_orig = df_ajustado["VL_BENEF_PENSAO"].copy()
    vl_tot_orig = df_ajustado["VL_TOT_PENSAO"].copy()

    grupo = df_ajustado.groupby("ID_INSTITUIDOR_MATRICULA")["VL_BENEF_PENSAO"]
    soma_inst = grupo.transform("sum")
    qtd_inst = grupo.transform("count")

    mask_abaixo_piso = soma_inst < (sal_minimo - tol)
    mask_acima_teto = soma_inst > (df_ajustado["VL_TETO_ESPECIFICO"] + tol)

    df_ajustado["VL_BENEF_PENSAO"] = np.select(
        [mask_abaixo_piso, mask_acima_teto],
        [
            np.round(sal_minimo / qtd_inst, 2),
            np.round(df_ajustado["VL_TETO_ESPECIFICO"] / qtd_inst, 2),
        ],
        default=df_ajustado["VL_BENEF_PENSAO"],
    )

    for mask_alvo, valor_alvo_col in [
        (mask_abaixo_piso, pd.Series(sal_minimo, index=df_ajustado.index)),
        (mask_acima_teto, df_ajustado["VL_TETO_ESPECIFICO"]),
    ]:
        if mask_alvo.any():
            sub = df_ajustado.loc[mask_alvo]
            soma_nova = sub.groupby("ID_INSTITUIDOR_MATRICULA")["VL_BENEF_PENSAO"].transform("sum")
            diff = (valor_alvo_col.loc[mask_alvo] - soma_nova).round(2)
            primeiros = ~sub["ID_INSTITUIDOR_MATRICULA"].duplicated(keep="first")
            idx_primeiro = sub.index[primeiros]
            df_ajustado.loc[idx_primeiro, "VL_BENEF_PENSAO"] = (
                df_ajustado.loc[idx_primeiro, "VL_BENEF_PENSAO"] + diff.loc[idx_primeiro]
            ).round(2)

    df_ajustado["VL_TOT_PENSAO"] = (
        df_ajustado.groupby("ID_INSTITUIDOR_MATRICULA")["VL_BENEF_PENSAO"]
        .transform("sum")
        .round(2)
    )

    ajustes_benef = int((df_ajustado["VL_BENEF_PENSAO"] != vl_benef_orig).sum())
    ajustes_tot = int((df_ajustado["VL_TOT_PENSAO"] != vl_tot_orig).sum())

    df_ajustado.to_parquet(caminho_saida, index=False)

    print(f"Total de registros de entrada: {total_entrada}")
    print(f"Total de registros de saída: {len(df_ajustado)}")
    print(f"VL_TETO_ESPECIFICO preenchido: {qtd_teto_ajustado}")
    print(f"Registros ajustados em VL_BENEF_PENSAO: {ajustes_benef}")
    print(f"Registros ajustados em VL_TOT_PENSAO: {ajustes_tot}")
    print(f"Arquivo salvo em: {caminho_saida}")


if __name__ == "__main__":
    executar()
