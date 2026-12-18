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

    # 1. Preencher VL_TETO_ESPECIFICO nulo no Executivo e uniformizar por instituidor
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

    # 2. Preencher apenas valores financeiros vazios quando a cota existir
    benef = pd.to_numeric(df_ajustado["VL_BENEF_PENSAO"], errors="coerce")
    tot = pd.to_numeric(df_ajustado["VL_TOT_PENSAO"], errors="coerce")
    quota = pd.to_numeric(df_ajustado["VL_PCT_QUOTA"], errors="coerce")

    vl_benef_orig = benef.copy()
    vl_tot_orig = tot.copy()

    mask_benef_vazio = benef.isna() & tot.notna() & quota.notna()
    benef.loc[mask_benef_vazio] = np.round(tot.loc[mask_benef_vazio] * (quota.loc[mask_benef_vazio] / 100.0), 2)

    mask_tot_vazio = tot.isna() & benef.notna() & quota.notna() & (quota > 0)
    tot.loc[mask_tot_vazio] = np.round(benef.loc[mask_tot_vazio] / (quota.loc[mask_tot_vazio] / 100.0), 2)

    # Quando VL_TOT_PENSAO e VL_PCT_QUOTA estiverem ambos vazios, assume benefício integral (100%)
    mask_tot_e_quota_vazios = tot.isna() & quota.isna() & benef.notna()
    tot.loc[mask_tot_e_quota_vazios] = benef.loc[mask_tot_e_quota_vazios]
    quota.loc[mask_tot_e_quota_vazios] = 100.0

    # Saneamento cirúrgico: se a soma das cotas de um mesmo benefício exceder 100%, ratear proporcionalmente ao benefício
    col_grupo_pensao = "ID_PENSAO+VINC_PENSAO" if "ID_PENSAO+VINC_PENSAO" in df_ajustado.columns else "ID_INSTITUIDOR_MATRICULA"
    soma_quota_grupo = quota.fillna(0.0).groupby(df_ajustado[col_grupo_pensao]).transform("sum")
    mask_excede_100 = (soma_quota_grupo > 100.05) & benef.notna()
    if mask_excede_100.any():
        soma_benef_grupo = benef.groupby(df_ajustado[col_grupo_pensao]).transform("sum")
        tot.loc[mask_excede_100] = soma_benef_grupo.loc[mask_excede_100].round(2)
        quota.loc[mask_excede_100] = np.where(
            soma_benef_grupo.loc[mask_excede_100] > 0,
            np.round((benef.loc[mask_excede_100] / soma_benef_grupo.loc[mask_excede_100]) * 100.0, 2),
            0.0,
        )

    df_ajustado["VL_BENEF_PENSAO"] = benef
    df_ajustado["VL_TOT_PENSAO"] = tot
    df_ajustado["VL_PCT_QUOTA"] = quota

    # 3. Validar limites de piso e teto nos registros preenchidos
    ambos_preenchidos = df_ajustado["VL_BENEF_PENSAO"].notna() & df_ajustado["VL_TOT_PENSAO"].notna()
    grupo = df_ajustado["VL_BENEF_PENSAO"].fillna(0.0).groupby(df_ajustado["ID_INSTITUIDOR_MATRICULA"])
    soma_inst = grupo.transform("sum")
    qtd_inst = df_ajustado.groupby("ID_INSTITUIDOR_MATRICULA")["ID_PENSIONISTA_MATRICULA"].transform("count")

    # Piso mínimo aplicável quando a soma das cotas do instituidor for 100% (ou cota nula)
    soma_quota_inst = quota.fillna(100.0).groupby(df_ajustado["ID_INSTITUIDOR_MATRICULA"]).transform("sum")
    cota_integral = (soma_quota_inst - 100.0).abs() <= tol

    mask_abaixo_piso = ambos_preenchidos & cota_integral & (soma_inst < (sal_minimo - tol))
    mask_acima_teto = ambos_preenchidos & (soma_inst > (df_ajustado["VL_TETO_ESPECIFICO"] + tol))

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

    # Atualizar VL_TOT_PENSAO nos grupos ajustados por piso/teto
    mask_grupo_ajustado = (mask_abaixo_piso | mask_acima_teto).groupby(df_ajustado["ID_INSTITUIDOR_MATRICULA"]).transform("any")
    soma_recalculada = df_ajustado.groupby("ID_INSTITUIDOR_MATRICULA")["VL_BENEF_PENSAO"].transform("sum").round(2)
    df_ajustado.loc[mask_grupo_ajustado, "VL_TOT_PENSAO"] = soma_recalculada.loc[mask_grupo_ajustado]

    ajustes_benef = int((df_ajustado["VL_BENEF_PENSAO"].fillna(-1) != vl_benef_orig.fillna(-1)).sum())
    ajustes_tot = int((df_ajustado["VL_TOT_PENSAO"].fillna(-1) != vl_tot_orig.fillna(-1)).sum())

    df_ajustado.to_parquet(caminho_saida, index=False)

    print(f"Total de registros de entrada: {total_entrada}")
    print(f"Total de registros de saída: {len(df_ajustado)}")
    print(f"VL_TETO_ESPECIFICO preenchido: {qtd_teto_ajustado}")
    print(f"Registros ajustados em VL_BENEF_PENSAO: {ajustes_benef}")
    print(f"Registros ajustados em VL_TOT_PENSAO: {ajustes_tot}")
    print(f"Arquivo salvo em: {caminho_saida}")


if __name__ == "__main__":
    executar()
