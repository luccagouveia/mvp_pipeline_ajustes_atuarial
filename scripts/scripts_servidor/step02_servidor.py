import pandas as pd
import os

def executar():
    caminho_entrada = os.path.join('.silver', '.silver_servidor', 'servidor_step01.parquet')
    caminho_saida = os.path.join('.silver', '.silver_servidor', 'servidor_step02.parquet')

    if not os.path.exists(caminho_entrada):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    os.makedirs(os.path.dirname(caminho_saida), exist_ok=True)
    print(f"Processando arquivo: {os.path.basename(caminho_entrada)}")

    df = pd.read_parquet(caminho_entrada)
    total_original = len(df)

    df['DT_ING_ENTE'] = pd.to_datetime(df['DT_ING_ENTE'], errors='coerce')
    df['DT_NASC_SERVIDOR'] = pd.to_datetime(df['DT_NASC_SERVIDOR'], errors='coerce')

    df['IDADE_ORIGINAL'] = (df['DT_ING_ENTE'] - df['DT_NASC_SERVIDOR']).dt.days // 365
    df_ajustado = df.copy()

    # Gatilho: DT_ING_ENTE em branco OU idade no ingresso < 18 anos
    mask_ajuste = df_ajustado['DT_ING_ENTE'].isna() | (df_ajustado['IDADE_ORIGINAL'] < 18)

    dt_limite = pd.Timestamp('2024-12-31')
    novos_dt_ing_ente = df_ajustado.loc[mask_ajuste, 'DT_NASC_SERVIDOR'] + pd.DateOffset(years=25)
    novos_dt_ing_ente = novos_dt_ing_ente.where(novos_dt_ing_ente <= dt_limite, dt_limite)
    df_ajustado.loc[mask_ajuste, 'DT_ING_ENTE'] = novos_dt_ing_ente

    df_ajustado['IDADE_AJUSTADA'] = (df_ajustado['DT_ING_ENTE'] - df_ajustado['DT_NASC_SERVIDOR']).dt.days // 365
    df_ajustado.to_parquet(caminho_saida, index=False)

    print(f"Total de registros no arquivo original: {total_original}")
    print(f"Total de registros no arquivo ajustado: {len(df_ajustado)}")
    print(f"Registros ajustados (nulo ou idade < 18): {int(mask_ajuste.sum())}")
    print(f"Arquivo salvo em: {caminho_saida}")

    df_verificacao = pd.DataFrame({
        'DT_NASC_SERVIDOR': df.loc[mask_ajuste, 'DT_NASC_SERVIDOR'],
        'DT_ING_ENTE_ORIGINAL': df.loc[mask_ajuste, 'DT_ING_ENTE'],
        'IDADE_ORIGINAL': df.loc[mask_ajuste, 'IDADE_ORIGINAL'],
        'DT_ING_ENTE_AJUSTADO': df_ajustado.loc[mask_ajuste, 'DT_ING_ENTE'],
        'IDADE_AJUSTADA': df_ajustado.loc[mask_ajuste, 'IDADE_AJUSTADA']
    })

    print("\n🔍 Registros ajustados (até 10 linhas):")
    print(df_verificacao.head(10))

if __name__ == "__main__":
    executar()
