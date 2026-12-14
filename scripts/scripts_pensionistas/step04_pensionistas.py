import os
import numpy as np
import pandas as pd

SAL_MINIMO = 1621.00
TETO_EXECUTIVO = 40824.10

CAMINHO_ENTRADA = os.path.join(".silver", ".silver_pensionistas", "step03_pensionistas.parquet")
CAMINHO_SAIDA = os.path.join(".silver", ".silver_pensionistas", "step04_pensionistas.parquet")

if not os.path.exists(CAMINHO_ENTRADA):
    raise FileNotFoundError(f"Arquivo não encontrado: {CAMINHO_ENTRADA}")

df = pd.read_parquet(CAMINHO_ENTRADA)
total_entrada = len(df)
df_ajustado = df.copy()

# 1. Preencher VL_TETO_ESPECIFICO em branco (R$ 40.824,10 quando CO_PODER == 1) e uniformizar por instituidor
df_ajustado["VL_TETO_ESPECIFICO"] = pd.to_numeric(df_ajustado["VL_TETO_ESPECIFICO"], errors="coerce")
mask_teto_nulo = df_ajustado["VL_TETO_ESPECIFICO"].isna() & (pd.to_numeric(df_ajustado["CO_PODER"], errors="coerce") == 1)
df_ajustado.loc[mask_teto_nulo, "VL_TETO_ESPECIFICO"] = TETO_EXECUTIVO
df_ajustado["VL_TETO_ESPECIFICO"] = (
    df_ajustado.groupby("ID_INSTITUIDOR_MATRICULA")["VL_TETO_ESPECIFICO"].transform("max").fillna(TETO_EXECUTIVO)
)
qtd_teto_ajustado = int(mask_teto_nulo.sum())

# 2. Garantir tipagem numérica dos benefícios
df_ajustado["VL_BENEF_PENSAO"] = pd.to_numeric(df_ajustado["VL_BENEF_PENSAO"], errors="coerce").fillna(0.0)
df_ajustado["VL_TOT_PENSAO"] = pd.to_numeric(df_ajustado["VL_TOT_PENSAO"], errors="coerce").fillna(0.0)

vl_benef_orig = df_ajustado["VL_BENEF_PENSAO"].copy()
vl_tot_orig = df_ajustado["VL_TOT_PENSAO"].copy()

# 3. Calcular soma e quantidade de pensionistas por instituidor
grupo = df_ajustado.groupby("ID_INSTITUIDOR_MATRICULA")["VL_BENEF_PENSAO"]
soma_inst = grupo.transform("sum")
qtd_inst = grupo.transform("count")

# 4. Ajustar VL_BENEF_PENSAO quando soma < 1.621,00 ou > VL_TETO_ESPECIFICO
mask_abaixo_piso = soma_inst < (SAL_MINIMO - 0.01)
mask_acima_teto = soma_inst > (df_ajustado["VL_TETO_ESPECIFICO"] + 0.01)

df_ajustado["VL_BENEF_PENSAO"] = np.select(
    [mask_abaixo_piso, mask_acima_teto],
    [
        np.round(SAL_MINIMO / qtd_inst, 2),
        np.round(df_ajustado["VL_TETO_ESPECIFICO"] / qtd_inst, 2),
    ],
    default=df_ajustado["VL_BENEF_PENSAO"],
)

# Ajuste fino de centavos no primeiro dependente para que a soma feche exatamente no piso/teto
for mask_alvo, valor_alvo_col in [
    (mask_abaixo_piso, pd.Series(SAL_MINIMO, index=df_ajustado.index)),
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

# 5. Recalcular VL_TOT_PENSAO somando os pensionistas do mesmo ID_INSTITUIDOR_MATRICULA
df_ajustado["VL_TOT_PENSAO"] = (
    df_ajustado.groupby("ID_INSTITUIDOR_MATRICULA")["VL_BENEF_PENSAO"].transform("sum").round(2)
)

ajustes_benef = int((df_ajustado["VL_BENEF_PENSAO"] != vl_benef_orig).sum())
ajustes_tot = int((df_ajustado["VL_TOT_PENSAO"] != vl_tot_orig).sum())

df_ajustado.to_parquet(CAMINHO_SAIDA, index=False)

print(f"Total de registros de entrada: {total_entrada}")
print(f"Total de registros de saída: {len(df_ajustado)}")
print(f"VL_TETO_ESPECIFICO preenchido: {qtd_teto_ajustado}")
print(f"Registros ajustados em VL_BENEF_PENSAO: {ajustes_benef}")
print(f"Registros ajustados em VL_TOT_PENSAO: {ajustes_tot}")
print(f"Arquivo salvo em: {CAMINHO_SAIDA}")
