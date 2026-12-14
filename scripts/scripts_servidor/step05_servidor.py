import numpy as np
import pandas as pd

SAL_MINIMO = 1621.00

input_path = ".silver/.silver_servidor/servidor_step04.parquet"
output_path = ".silver/.silver_servidor/servidor_step05.parquet"

def ajustar_valores():
    df = pd.read_parquet(input_path)
    total_original = len(df)

    for col in ["VL_BASE_CALCULO", "VL_REMUNERACAO", "VL_TETO_ESPECIFICO"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 1. Calcular médias saneadas por carreira (apenas registros válidos dentro de [SAL_MINIMO, VL_TETO_ESPECIFICO])
    valido_remu = (
        df["VL_REMUNERACAO"].notna()
        & (df["VL_REMUNERACAO"] >= SAL_MINIMO)
        & (df["VL_REMUNERACAO"] <= df["VL_TETO_ESPECIFICO"])
    )
    media_remu_carreira = (
        df.where(valido_remu)
        .groupby("NO_CARREIRA")["VL_REMUNERACAO"]
        .transform("mean")
        .round(2)
        .fillna(SAL_MINIMO)
    )

    valido_base = (
        df["VL_BASE_CALCULO"].notna()
        & (df["VL_BASE_CALCULO"] >= SAL_MINIMO)
        & (df["VL_BASE_CALCULO"] <= df["VL_TETO_ESPECIFICO"])
    )
    media_base_carreira = (
        df.where(valido_base)
        .groupby("NO_CARREIRA")["VL_BASE_CALCULO"]
        .transform("mean")
        .round(2)
        .fillna(SAL_MINIMO)
    )

    # 2. Identificar gatilhos de inconsistência
    mask_remu_invalida = ~valido_remu
    mask_base_invalida = ~valido_base

    ajustes_remu = int(mask_remu_invalida.sum())
    ajustes_base = int(mask_base_invalida.sum())

    # 3. Aplicar imputação pela média da carreira (respeitando piso e teto)
    df.loc[mask_remu_invalida, "VL_REMUNERACAO"] = np.minimum(
        np.maximum(media_remu_carreira.loc[mask_remu_invalida], SAL_MINIMO),
        df.loc[mask_remu_invalida, "VL_TETO_ESPECIFICO"],
    ).round(2)

    df.loc[mask_base_invalida, "VL_BASE_CALCULO"] = np.minimum(
        np.maximum(media_base_carreira.loc[mask_base_invalida], SAL_MINIMO),
        df.loc[mask_base_invalida, "VL_TETO_ESPECIFICO"],
    ).round(2)

    # 4. Garantir consistência: VL_BASE_CALCULO não excede VL_REMUNERACAO nos registros ajustados
    mask_base_maior_remu = mask_base_invalida & (df["VL_BASE_CALCULO"] > df["VL_REMUNERACAO"])
    df.loc[mask_base_maior_remu, "VL_BASE_CALCULO"] = df.loc[mask_base_maior_remu, "VL_REMUNERACAO"]

    df.to_parquet(output_path, index=False)

    print("Ajustes realizados por média da carreira (NO_CARREIRA):")
    print(f" - VL_REMUNERACAO ajustada: {ajustes_remu} registros")
    print(f" - VL_BASE_CALCULO ajustada: {ajustes_base} registros")
    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {output_path}")

if __name__ == "__main__":
    ajustar_valores()

