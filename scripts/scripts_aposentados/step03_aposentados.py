import os
import numpy as np
import pandas as pd

CAMINHO_ENTRADA = os.path.join(".silver", ".silver_aposentados", "step02_aposentados.parquet")
CAMINHO_SAIDA = os.path.join(".silver", ".silver_aposentados", "step03_aposentados.parquet")

def ajustar_dt_ing_serv_pub():
    df = pd.read_parquet(CAMINHO_ENTRADA)

    if "DT_ING_ENTE" in df.columns:
        col_ente = "DT_ING_ENTE"
    elif "DATA DE INGRESSO NO ENTE" in df.columns:
        col_ente = "DATA DE INGRESSO NO ENTE"
    else:
        raise KeyError("Nenhuma coluna de data de ingresso encontrada: 'DT_ING_ENTE' ou 'DATA DE INGRESSO NO ENTE'")

    df["DT_ING_SERV_PUB"] = pd.to_datetime(df["DT_ING_SERV_PUB"], errors="coerce", dayfirst=True)
    df["DT_NASC_APOSENTADO"] = pd.to_datetime(df["DT_NASC_APOSENTADO"], errors="coerce", dayfirst=True)
    df[col_ente] = pd.to_datetime(df[col_ente], errors="coerce", dayfirst=True)

    df["DT_ING_SERV_PUB_ORIG"] = df["DT_ING_SERV_PUB"]

    # Idade no ingresso no serviço público
    idade_serv_pub = (df["DT_ING_SERV_PUB"] - df["DT_NASC_APOSENTADO"]).dt.days // 365

    # Gatilho: em branco OR idade < 18 anos OR posterior a DT_ING_ENTE
    mask_ajuste = (
        df["DT_ING_SERV_PUB"].isna()
        | (idade_serv_pub < 18)
        | (df["DT_ING_SERV_PUB"] > df[col_ente])
    )

    df.loc[mask_ajuste, "DT_ING_SERV_PUB"] = df.loc[mask_ajuste, col_ente]

    mask_alterado = df["DT_ING_SERV_PUB"].fillna(pd.Timestamp.min) != df["DT_ING_SERV_PUB_ORIG"].fillna(pd.Timestamp.min)
    qtd_ajustes = int(mask_alterado.sum())

    print("\n🔍 Registros ajustados (até 10 linhas):")
    print(df.loc[mask_alterado, [
        "ID_APOSENTADO_MATRICULA",
        col_ente,
        "DT_NASC_APOSENTADO",
        "DT_ING_SERV_PUB_ORIG",
        "DT_ING_SERV_PUB",
    ]].head(10).to_string(index=False))

    print("\n📊 Resumo das alterações:")
    print(f"→ DT_ING_SERV_PUB ajustado em {qtd_ajustes} registros")

    df.drop(columns=["DT_ING_SERV_PUB_ORIG"], inplace=True)
    df.to_parquet(CAMINHO_SAIDA, index=False)

    print(f"\n✅ Total de registros no arquivo original: {len(df)}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {CAMINHO_SAIDA}")

if __name__ == "__main__":
    ajustar_dt_ing_serv_pub()
