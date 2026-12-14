import pandas as pd
import os

def executar():
    caminho_entrada = os.path.join('.silver', '.silver_aposentados', 'step01_aposentados.parquet')
    caminho_saida = os.path.join('.silver', '.silver_aposentados', 'step02_aposentados.parquet')

    if not os.path.exists(caminho_entrada):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    os.makedirs(os.path.dirname(caminho_saida), exist_ok=True)
    print(f"Processando arquivo: {os.path.basename(caminho_entrada)}")

    df = pd.read_parquet(caminho_entrada)
    total_original = len(df)

    col_ingresso = None
    if 'DT_ING_ENTE' in df.columns:
        col_ingresso = 'DT_ING_ENTE'
    elif 'DATA DE INGRESSO NO ENTE' in df.columns:
        col_ingresso = 'DATA DE INGRESSO NO ENTE'
    else:
        raise KeyError("Nenhuma coluna de data de ingresso encontrada: 'DT_ING_ENTE' ou 'DATA DE INGRESSO NO ENTE'")

    df[col_ingresso] = pd.to_datetime(df[col_ingresso], errors='coerce')
    df['DT_NASC_APOSENTADO'] = pd.to_datetime(df['DT_NASC_APOSENTADO'], errors='coerce')

    df['IDADE_ORIGINAL'] = (df[col_ingresso] - df['DT_NASC_APOSENTADO']).dt.days // 365
    df_ajustado = df.copy()

    # Gatilho: DT_ING_ENTE em branco OU idade no ingresso < 18 anos
    mask_ajuste = df_ajustado[col_ingresso].isna() | (df_ajustado['IDADE_ORIGINAL'] < 18)

    dt_limite = pd.Timestamp('2024-12-31')
    novos_dt_ing_ente = df_ajustado.loc[mask_ajuste, 'DT_NASC_APOSENTADO'] + pd.DateOffset(years=25)
    novos_dt_ing_ente = novos_dt_ing_ente.where(novos_dt_ing_ente <= dt_limite, dt_limite)
    df_ajustado.loc[mask_ajuste, col_ingresso] = novos_dt_ing_ente

    df_ajustado['IDADE_AJUSTADA'] = (df_ajustado[col_ingresso] - df_ajustado['DT_NASC_APOSENTADO']).dt.days // 365
    df_ajustado.to_parquet(caminho_saida, index=False)

    print(f"Total de registros no arquivo original: {total_original}")
    print(f"Total de registros no arquivo ajustado: {len(df_ajustado)}")
    print(f"Registros ajustados (nulo ou idade < 18): {int(mask_ajuste.sum())}")
    print(f"Arquivo salvo em: {caminho_saida}")

    df_verificacao = pd.DataFrame({
        'DT_NASC_APOSENTADO': df.loc[mask_ajuste, 'DT_NASC_APOSENTADO'],
        'DT_ING_ENTE_ORIGINAL': df.loc[mask_ajuste, col_ingresso],
        'IDADE_ORIGINAL': df.loc[mask_ajuste, 'IDADE_ORIGINAL'],
        'DT_ING_ENTE_AJUSTADO': df_ajustado.loc[mask_ajuste, col_ingresso],
        'IDADE_AJUSTADA': df_ajustado.loc[mask_ajuste, 'IDADE_AJUSTADA']
    })

    print("\n🔍 Registros ajustados (até 10 linhas):")
    print(df_verificacao.head(10))

if __name__ == "__main__":
    executar()
