import glob
import os
import pandas as pd

os.makedirs('./.silver/.silver_aposentados', exist_ok=True)

arquivos_aposentados = glob.glob('./.raw/aposentados_*.xlsx')

def mais_recente(lista_arquivos):
    return max(lista_arquivos, key=os.path.getmtime) if lista_arquivos else None

arquivo_aposentados = mais_recente(arquivos_aposentados)

if not arquivo_aposentados:
    raise FileNotFoundError("Nenhum arquivo com 'aposentados_' encontrado na pasta .raw.")

df = pd.read_excel(arquivo_aposentados, engine='openpyxl')

# Padronizar colunas de texto/identificadores mistos para evitar ArrowTypeError no Parquet
for col in df.select_dtypes(include=['object', 'string']).columns:
    df[col] = df[col].where(df[col].isna(), df[col].astype(str)).astype('string')

df.to_parquet('./.silver/.silver_aposentados/step01_aposentados.parquet', index=False)

print(f"Arquivo processado: {os.path.basename(arquivo_aposentados)}")
print(f"Registros totais: {len(df)}")
print(f"Total de colunas: {len(df.columns)}")
print(f"Nomes das colunas: {df.columns.tolist()}")
