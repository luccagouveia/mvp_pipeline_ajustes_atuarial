import os
import pandas as pd

CAMINHO_ENTRADA = os.path.join(".silver", ".silver_servidor", "servidor_step02.parquet")
CAMINHO_SAIDA = os.path.join(".silver", ".silver_servidor", "servidor_step03.parquet")

def ajustar_datas():
    df = pd.read_parquet(CAMINHO_ENTRADA)

    campos_data = ["DT_ING_SERV_PUB", "DT_ING_CARREIRA", "DT_ING_CARGO", "DT_NASC_SERVIDOR", "DT_ING_ENTE"]
    for campo in campos_data:
        df[campo] = pd.to_datetime(df[campo], errors="coerce", dayfirst=True)

    df["DT_ING_SERV_PUB_ORIG"] = df["DT_ING_SERV_PUB"]
    df["DT_ING_CARREIRA_ORIG"] = df["DT_ING_CARREIRA"]
    df["DT_ING_CARGO_ORIG"] = df["DT_ING_CARGO"]

    # 1. DT_ING_SERV_PUB: em branco OR idade < 18 OR posterior a DT_ING_ENTE -> igualar a DT_ING_ENTE
    idade_sp = (df["DT_ING_SERV_PUB"] - df["DT_NASC_SERVIDOR"]).dt.days // 365
    mask_sp = df["DT_ING_SERV_PUB"].isna() | (idade_sp < 18) | (df["DT_ING_SERV_PUB"] > df["DT_ING_ENTE"])
    df.loc[mask_sp, "DT_ING_SERV_PUB"] = df.loc[mask_sp, "DT_ING_ENTE"]

    # 2. DT_ING_CARREIRA e DT_ING_CARGO: em branco OR idade < 18 OR anterior a DT_ING_ENTE -> igualar a DT_ING_ENTE
    for campo in ["DT_ING_CARREIRA", "DT_ING_CARGO"]:
        idade_campo = (df[campo] - df["DT_NASC_SERVIDOR"]).dt.days // 365
        mask_campo = df[campo].isna() | (idade_campo < 18) | (df[campo] < df["DT_ING_ENTE"])
        df.loc[mask_campo, campo] = df.loc[mask_campo, "DT_ING_ENTE"]

    qtd_sp = int((df["DT_ING_SERV_PUB"].fillna(pd.Timestamp.min) != df["DT_ING_SERV_PUB_ORIG"].fillna(pd.Timestamp.min)).sum())
    qtd_cr = int((df["DT_ING_CARREIRA"].fillna(pd.Timestamp.min) != df["DT_ING_CARREIRA_ORIG"].fillna(pd.Timestamp.min)).sum())
    qtd_cg = int((df["DT_ING_CARGO"].fillna(pd.Timestamp.min) != df["DT_ING_CARGO_ORIG"].fillna(pd.Timestamp.min)).sum())

    mask_geral = (
        (df["DT_ING_SERV_PUB"].fillna(pd.Timestamp.min) != df["DT_ING_SERV_PUB_ORIG"].fillna(pd.Timestamp.min))
        | (df["DT_ING_CARREIRA"].fillna(pd.Timestamp.min) != df["DT_ING_CARREIRA_ORIG"].fillna(pd.Timestamp.min))
        | (df["DT_ING_CARGO"].fillna(pd.Timestamp.min) != df["DT_ING_CARGO_ORIG"].fillna(pd.Timestamp.min))
    )

    print("\n🔍 Registros ajustados (até 10 linhas):")
    print(df.loc[mask_geral, [
        "ID_SERVIDOR_MATRICULA",
        "DT_ING_ENTE",
        "DT_ING_SERV_PUB_ORIG", "DT_ING_SERV_PUB",
        "DT_ING_CARREIRA_ORIG", "DT_ING_CARREIRA",
        "DT_ING_CARGO_ORIG", "DT_ING_CARGO",
    ]].head(10).to_string(index=False))

    print("\n📊 Resumo das alterações:")
    print(f"→ DT_ING_SERV_PUB ajustado em {qtd_sp} registros")
    print(f"→ DT_ING_CARREIRA ajustado em {qtd_cr} registros")
    print(f"→ DT_ING_CARGO ajustado em {qtd_cg} registros")

    df.drop(columns=["DT_ING_SERV_PUB_ORIG", "DT_ING_CARREIRA_ORIG", "DT_ING_CARGO_ORIG"], inplace=True)
    df.to_parquet(CAMINHO_SAIDA, index=False)

    print(f"\n✅ Total de registros no arquivo original: {len(df)}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {CAMINHO_SAIDA}")

if __name__ == "__main__":
    ajustar_datas()
