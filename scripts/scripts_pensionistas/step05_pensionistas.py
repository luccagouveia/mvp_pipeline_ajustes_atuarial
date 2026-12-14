import os
import numpy as np
import pandas as pd

CAMINHO_ENTRADA = os.path.join(".silver", ".silver_pensionistas", "step04_pensionistas.parquet")
CAMINHO_SAIDA = os.path.join(".silver", ".silver_pensionistas", "step05_pensionistas.parquet")

if not os.path.exists(CAMINHO_ENTRADA):
    raise FileNotFoundError(f"Arquivo não encontrado: {CAMINHO_ENTRADA}")

df = pd.read_parquet(CAMINHO_ENTRADA)
total_entrada = len(df)

df["VL_PCT_QUOTA"] = pd.to_numeric(df["VL_PCT_QUOTA"], errors="coerce")
quota_orig = df["VL_PCT_QUOTA"].copy()

# Identificar instituidores com cota nula/zerada ou soma diferente de 100
soma_quota_inst = df.groupby("ID_INSTITUIDOR_MATRICULA")["VL_PCT_QUOTA"].transform("sum")
tem_quota_invalida = (
    df["VL_PCT_QUOTA"].isna() | (df["VL_PCT_QUOTA"] <= 0)
).groupby(df["ID_INSTITUIDOR_MATRICULA"]).transform("any")

mask_recalcular = tem_quota_invalida | ((soma_quota_inst - 100.0).abs() > 0.01)

# Calcular quota proporcional: VL_BENEF_PENSAO / VL_TOT_PENSAO * 100
quota_calc = np.where(
    df["VL_TOT_PENSAO"] > 0,
    np.round((df["VL_BENEF_PENSAO"] / df["VL_TOT_PENSAO"]) * 100.0, 2),
    0.0,
)

df.loc[mask_recalcular, "VL_PCT_QUOTA"] = quota_calc[mask_recalcular]

# Garantir que a soma das cotas do instituidor feche exatamente em 100.00
if mask_recalcular.any():
    sub = df.loc[mask_recalcular]
    soma_nova = sub.groupby("ID_INSTITUIDOR_MATRICULA")["VL_PCT_QUOTA"].transform("sum")
    diff = (100.0 - soma_nova).round(2)
    primeiros = ~sub["ID_INSTITUIDOR_MATRICULA"].duplicated(keep="first")
    idx_primeiro = sub.index[primeiros]
    df.loc[idx_primeiro, "VL_PCT_QUOTA"] = (
        df.loc[idx_primeiro, "VL_PCT_QUOTA"] + diff.loc[idx_primeiro]
    ).round(2)

mask_ajuste = (df["VL_PCT_QUOTA"].fillna(-1) != quota_orig.fillna(-1))
ajustes_realizados = int(mask_ajuste.sum())

print("🔍 Registros ajustados em VL_PCT_QUOTA (até 10 linhas):")
print(
    df.loc[
        mask_ajuste,
        ["ID_INSTITUIDOR_MATRICULA", "ID_PENSIONISTA_MATRICULA", "VL_BENEF_PENSAO", "VL_TOT_PENSAO", "VL_PCT_QUOTA"],
    ].head(10)
)

df.to_parquet(CAMINHO_SAIDA, index=False)

print(f"\nTotal de registros de entrada: {total_entrada}")
print(f"Total de registros de saída: {len(df)}")
print(f"Registros ajustados em VL_PCT_QUOTA: {ajustes_realizados}")
print(f"Arquivo salvo em: {CAMINHO_SAIDA}")
