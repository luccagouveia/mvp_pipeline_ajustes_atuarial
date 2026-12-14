import numpy as np
import pandas as pd

SAL_MINIMO = 1621.00

input_path = ".silver/.silver_servidor/servidor_step05.parquet"
output_path = ".silver/.silver_servidor/servidor_step06.parquet"

def ajustar_contribuicao():
    df = pd.read_parquet(input_path)
    total_original = len(df)

    df["VL_BASE_CALCULO"] = pd.to_numeric(df["VL_BASE_CALCULO"], errors="coerce")
    df["VL_CONTRIBUICAO"] = pd.to_numeric(df["VL_CONTRIBUICAO"], errors="coerce")

    # Calcular 14% sobre VL_BASE_CALCULO; se <= SAL_MINIMO, contribuição = 0
    contrib_calc = np.where(
        df["VL_BASE_CALCULO"] <= SAL_MINIMO,
        0.0,
        np.round(df["VL_BASE_CALCULO"] * 0.14, 2),
    )

    # Identificar registros com contribuição nula ou divergente (> R$ 0,01)
    ajustes = df["VL_CONTRIBUICAO"].isna() | ((df["VL_CONTRIBUICAO"] - contrib_calc).abs() > 0.01)
    quantidade_ajustes = int(ajustes.sum())

    df.loc[ajustes, "VL_CONTRIBUICAO"] = contrib_calc[ajustes]
    df.to_parquet(output_path, index=False)

    print(f"Quantidade de registros ajustados em VL_CONTRIBUICAO: {quantidade_ajustes}")
    print("\nVisualização das 10 primeiras linhas após os ajustes:")
    print(df[["ID_SERVIDOR_MATRICULA", "VL_BASE_CALCULO", "VL_CONTRIBUICAO"]].head(10))
    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {output_path}")

if __name__ == "__main__":
    ajustar_contribuicao()
