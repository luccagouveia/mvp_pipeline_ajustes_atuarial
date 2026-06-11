import pandas as pd
import os

# Constante legal
SAL_MINIMO = 1621

# Caminhos
CAMINHO_ENTRADA = os.path.join(".silver", ".silver_pensionistas", "step05_pensionistas.parquet")
CAMINHO_SAIDA = os.path.join(".silver", ".silver_pensionistas", "step06_pensionistas.parquet")

# Verificar existência
if not os.path.exists(CAMINHO_ENTRADA):
    raise FileNotFoundError(f"Arquivo não encontrado: {CAMINHO_ENTRADA}")

# Carregar dados
df = pd.read_parquet(CAMINHO_ENTRADA)

total_registros = len(df)

# =========================================================
# ✅ TIPAGEM SEGURA
# =========================================================
df["VL_TOT_PENSAO"] = pd.to_numeric(df["VL_TOT_PENSAO"], errors="coerce")
df["VL_PCT_QUOTA"] = pd.to_numeric(df["VL_PCT_QUOTA"], errors="coerce").fillna(0)

# 👉 FUNDAMENTAL: tratar contribuição original
df["VL_CONTRIBUICAO"] = pd.to_numeric(df.get("VL_CONTRIBUICAO"), errors="coerce")

# =========================================================
# ✅ NORMALIZAR QUOTA
# =========================================================
df["QUOTA_PROPORCAO"] = df["VL_PCT_QUOTA"] / 100

# =========================================================
# ✅ CÁLCULO
# =========================================================
base_excedente = (df["VL_TOT_PENSAO"] - SAL_MINIMO).clip(lower=0)

df["VL_CONTRIBUICAO_CALCULADA"] = (
    base_excedente * df["QUOTA_PROPORCAO"] * 0.14
).round(2)

# =========================================================
# ✅ REGRA FINAL DE AJUSTE (CORRIGIDA)
# =========================================================

# 1. Ajustar quando está vazio OU diferente
mask_ajuste = (
    df["VL_CONTRIBUICAO"].isna() |
    ((df["VL_CONTRIBUICAO"] - df["VL_CONTRIBUICAO_CALCULADA"]).abs() > 0.01)
)

qtd_ajustes = mask_ajuste.sum()

df.loc[mask_ajuste, "VL_CONTRIBUICAO"] = df.loc[mask_ajuste, "VL_CONTRIBUICAO_CALCULADA"]

# 2. REGRA LEGAL — até salário mínimo = 0
df.loc[df["VL_TOT_PENSAO"] <= SAL_MINIMO, "VL_CONTRIBUICAO"] = 0

# =========================================================
# ✅ GARANTIR ZERO EM NULOS RESIDUAIS
# =========================================================
df["VL_CONTRIBUICAO"] = df["VL_CONTRIBUICAO"].fillna(0)

# =========================================================
# ✅ LIMPEZA
# =========================================================
df.drop(columns=["VL_CONTRIBUICAO_CALCULADA", "QUOTA_PROPORCAO"], inplace=True)

# =========================================================
# ✅ SALVAR
# =========================================================
df.to_parquet(CAMINHO_SAIDA, index=False)

# =========================================================
# ✅ LOG
# =========================================================
print(f"✅ Total de registros processados: {total_registros}")
print(f"✅ Registros ajustados: {qtd_ajustes}")
print(f"📁 Arquivo salvo em: {CAMINHO_SAIDA}")
print(f"✅ Regra aplicada: 14% sobre excedente (R$ {SAL_MINIMO}) proporcional à quota")
