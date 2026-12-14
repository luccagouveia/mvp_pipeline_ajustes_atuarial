import glob
import os
import pandas as pd

os.makedirs('./gold/', exist_ok=True)
os.makedirs('./.silver/.silver_servidor', exist_ok=True)

# Aceita tanto servidor_*.xlsx quanto servidores_*.xlsx
arquivos_servidor = glob.glob('./.raw/servidor_*.xlsx') + glob.glob('./.raw/servidores_*.xlsx')

def mais_recente(lista_arquivos):
    return max(lista_arquivos, key=os.path.getmtime) if lista_arquivos else None

arquivo_servidor = mais_recente(arquivos_servidor)

if not arquivo_servidor:
    raise FileNotFoundError("Nenhum arquivo com 'servidor_' ou 'servidores_' encontrado na pasta .raw.")

df = pd.read_excel(arquivo_servidor, engine='openpyxl')

# Filtrar registros de servidores comissionados sem contribuição e vínculo tipo 4
filtro_comissionados = (
    df['VL_BASE_CALCULO'].isna() &
    df['VL_CONTRIBUICAO'].isna() &
    (df['CO_TIPO_VINCULO'] == 4)
)

df_comissionados = df[filtro_comissionados].copy()
df_comissionados.to_excel('./gold/servidor_cargo_comissao.xlsx', index=False)

df_restante = df[~filtro_comissionados].copy()

# Padronizar colunas de texto/identificadores mistos para evitar ArrowTypeError no Parquet
for col in df_restante.select_dtypes(include=['object', 'string']).columns:
    df_restante[col] = df_restante[col].where(df_restante[col].isna(), df_restante[col].astype(str)).astype('string')

df_restante.to_parquet('./.silver/.silver_servidor/servidor_step01.parquet', index=False)

print(f"Arquivo processado: {os.path.basename(arquivo_servidor)}")
print(f"Registros totais: {len(df)}")
print(f"Registros comissionados extraídos: {len(df_comissionados)}")
print(f"Registros restantes salvos em Parquet: {len(df_restante)}")
