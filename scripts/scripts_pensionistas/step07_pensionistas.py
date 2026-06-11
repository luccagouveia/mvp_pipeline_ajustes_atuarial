import pandas as pd
import os
from datetime import datetime

# Caminhos CORRETOS
CAMINHO_ENTRADA = os.path.join(".silver", ".silver_pensionistas", "step06_pensionistas.parquet")
CAMINHO_SAIDA = os.path.join(".silver", ".silver_pensionistas", "step07_pensionistas.parquet")

# Verificar se o arquivo existe
if not os.path.exists(CAMINHO_ENTRADA):
    raise FileNotFoundError(f"Arquivo não encontrado: {CAMINHO_ENTRADA}")

# Carregar os dados
df = pd.read_parquet(CAMINHO_ENTRADA)

# Contagem inicial
total_entrada = len(df)

# Data-base para cálculo da idade
data_base = datetime.strptime("01/09/2025", "%d/%m/%Y")

# =========================================================
# AJUSTE 1: CO_TIPO_RELACAO
# =========================================================
qtde_relacao_antes = df['CO_TIPO_RELACAO'].isna().sum()
df['CO_TIPO_RELACAO'] = df['CO_TIPO_RELACAO'].fillna(6)

# =========================================================
# AJUSTE 2: CO_CONDICAO
# =========================================================
df['CO_CONDICAO'] = df['CO_TIPO_RELACAO'].apply(lambda x: 2 if x == 3 else 1)

# =========================================================
# AJUSTE 3: CO_DURACAO
# =========================================================
df['DT_NASC_PENSIONISTA'] = pd.to_datetime(
    df['DT_NASC_PENSIONISTA'],
    format="%d/%m/%Y",
    errors='coerce'
)

df['idade_pensionista'] = df['DT_NASC_PENSIONISTA'].apply(
    lambda x: data_base.year - x.year - ((data_base.month, data_base.day) < (x.month, x.day))
    if pd.notnull(x) else None
)

df['CO_DURACAO'] = df['idade_pensionista'].apply(
    lambda x: 2 if x is not None and x < 21 else 1
)

# =========================================================
# AJUSTE 4: NU_TEMPO_DURACAO
# =========================================================
df['NU_TEMPO_DURACAO'] = df.apply(
    lambda row: max(21 - row['idade_pensionista'], 0)
    if row['CO_DURACAO'] == 2 and row['idade_pensionista'] is not None
    else None,
    axis=1
)

qtde_tempo_duracao = df['NU_TEMPO_DURACAO'].notna().sum()

# =========================================================
# SALVAR (AGORA CORRETO ✅)
# =========================================================
df.to_parquet(CAMINHO_SAIDA, index=False)

# =========================================================
# LOG
# =========================================================
print("🔧 AJUSTES REALIZADOS")
print(f"1. CO_TIPO_RELACAO ajustado: {qtde_relacao_antes} registros preenchidos.")
print(f"2. CO_CONDICAO distribuída.")
print(f"3. CO_DURACAO calculada.")
print(f"4. NU_TEMPO_DURACAO calculado para {qtde_tempo_duracao} registros.")
print(f"\n✅ Total de entrada: {total_entrada}")
print(f"📁 Arquivo salvo em: {CAMINHO_SAIDA}")