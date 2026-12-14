import os
from datetime import datetime
import numpy as np
import pandas as pd

CAMINHO_ENTRADA = os.path.join(".silver", ".silver_pensionistas", "step06_pensionistas.parquet")
CAMINHO_SAIDA = os.path.join(".silver", ".silver_pensionistas", "step07_pensionistas.parquet")

if not os.path.exists(CAMINHO_ENTRADA):
    raise FileNotFoundError(f"Arquivo não encontrado: {CAMINHO_ENTRADA}")

df = pd.read_parquet(CAMINHO_ENTRADA)
total_entrada = len(df)

# Data-base da competência (09/2026)
data_base = datetime.strptime("01/09/2026", "%d/%m/%Y")

# =========================================================
# AJUSTE 1: CO_TIPO_RELACAO
# =========================================================
df["CO_TIPO_RELACAO"] = pd.to_numeric(df["CO_TIPO_RELACAO"], errors="coerce")
qtde_relacao_antes = int(df["CO_TIPO_RELACAO"].isna().sum())
df["CO_TIPO_RELACAO"] = df["CO_TIPO_RELACAO"].fillna(6).astype(int)

# =========================================================
# AJUSTE 2: CO_CONDICAO (2 = Inválido quando relação == 3, 1 = Válido demais)
# =========================================================
df["CO_CONDICAO"] = np.where(df["CO_TIPO_RELACAO"] == 3, 2, 1)

# =========================================================
# AJUSTE 3: CO_DURACAO (1 = Vitalício para Filho Inválido ou >= 21 anos; 2 = Temporário < 21 anos)
# =========================================================
dt_nasc = pd.to_datetime(df["DT_NASC_PENSIONISTA"], format="%d/%m/%Y", errors="coerce")
mask_nat = dt_nasc.isna() & df["DT_NASC_PENSIONISTA"].notna()
if mask_nat.any():
    dt_nasc.loc[mask_nat] = pd.to_datetime(df.loc[mask_nat, "DT_NASC_PENSIONISTA"], errors="coerce")

df["idade_pensionista"] = dt_nasc.apply(
    lambda x: data_base.year - x.year - ((data_base.month, data_base.day) < (x.month, x.day))
    if pd.notnull(x) else None
)

eh_filho_invalido = (df["CO_TIPO_RELACAO"] == 3) | (df["CO_CONDICAO"] == 2)
eh_menor_21 = df["idade_pensionista"].notna() & (df["idade_pensionista"] < 21)

df["CO_DURACAO"] = np.where((~eh_filho_invalido) & eh_menor_21, 2, 1)

# =========================================================
# AJUSTE 4: NU_TEMPO_DURACAO (anos até 21 para Temporário, 0 para Vitalício)
# =========================================================
df["NU_TEMPO_DURACAO"] = np.where(
    df["CO_DURACAO"] == 2,
    np.maximum(21 - df["idade_pensionista"].fillna(21), 0),
    0,
).astype(int)

qtde_temporarios = int((df["CO_DURACAO"] == 2).sum())

df.to_parquet(CAMINHO_SAIDA, index=False)

print("🔧 AJUSTES REALIZADOS")
print(f"1. CO_TIPO_RELACAO ajustado: {qtde_relacao_antes} registros preenchidos.")
print(f"2. CO_CONDICAO distribuída (Inválidos: {int((df['CO_CONDICAO'] == 2).sum())}).")
print(f"3. CO_DURACAO calculada (Temporários: {qtde_temporarios} | Vitalícios: {int((df['CO_DURACAO'] == 1).sum())}).")
print(f"4. NU_TEMPO_DURACAO preenchido (0 para vitalícios, anos até 21 para temporários).")
print(f"\n✅ Total de entrada: {total_entrada}")
print(f"📁 Arquivo salvo em: {CAMINHO_SAIDA}")
