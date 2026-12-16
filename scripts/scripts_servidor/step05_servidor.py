from pathlib import Path
import sys

import numpy as np
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import load_config, resolve_path


def _sanear_coluna_valor(
    df: pd.DataFrame,
    coluna: str,
    sal_minimo: float,
) -> tuple[pd.Series, pd.Series, int, int]:
    """Imputa média saneada da carreira para nulos/abaixo do piso e limita acima do teto."""
    serie = df[coluna].copy()
    teto = df["VL_TETO_ESPECIFICO"]

    valido = serie.notna() & (serie >= sal_minimo) & (serie <= teto)
    media_por_carreira = df.loc[valido].groupby("NO_CARREIRA")[coluna].mean().round(2)
    media_imputada = df["NO_CARREIRA"].map(media_por_carreira).fillna(sal_minimo)

    mask_imputar = serie.isna() | (serie < sal_minimo)
    mask_teto = serie > teto

    serie.loc[mask_imputar] = np.minimum(
        np.maximum(media_imputada.loc[mask_imputar], sal_minimo),
        teto.loc[mask_imputar],
    ).round(2)
    serie.loc[mask_teto] = teto.loc[mask_teto]

    return serie, mask_imputar, int(mask_imputar.sum()), int(mask_teto.sum())


def ajustar_valores():
    cfg = load_config()
    sal_minimo = float(cfg["parametros_financeiros"]["salario_minimo"])
    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_servidor")
    input_path = silver_dir / "servidor_step04.parquet"
    output_path = silver_dir / "servidor_step05.parquet"

    df = pd.read_parquet(input_path)
    total_original = len(df)

    for col in ["VL_BASE_CALCULO", "VL_REMUNERACAO", "VL_TETO_ESPECIFICO"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["VL_REMUNERACAO"], _, remu_imp, remu_teto = _sanear_coluna_valor(
        df, "VL_REMUNERACAO", sal_minimo
    )
    df["VL_BASE_CALCULO"], mask_base_imp, base_imp, base_teto = _sanear_coluna_valor(
        df, "VL_BASE_CALCULO", sal_minimo
    )

    # Garante que apenas valores imputados de VL_BASE_CALCULO não ultrapassem VL_REMUNERACAO,
    # preservando eventuais diferenças legítimas da folha oficial.
    mask_base_maior_remu = mask_base_imp & (df["VL_BASE_CALCULO"] > df["VL_REMUNERACAO"])
    df.loc[mask_base_maior_remu, "VL_BASE_CALCULO"] = df.loc[
        mask_base_maior_remu, "VL_REMUNERACAO"
    ]

    qtd_divergencia_origem = int((df["VL_BASE_CALCULO"] > df["VL_REMUNERACAO"]).sum())

    df.to_parquet(output_path, index=False)

    print("Ajustes realizados em remuneração e base de cálculo:")
    print(f" - VL_REMUNERACAO imputada (nulo/<piso): {remu_imp} | limitada ao teto: {remu_teto}")
    print(f" - VL_BASE_CALCULO imputada (nulo/<piso): {base_imp} | limitada ao teto: {base_teto}")
    print(
        f" - Registros preservados com VL_BASE_CALCULO > VL_REMUNERACAO (origem): {qtd_divergencia_origem}"
    )
    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {output_path}")


if __name__ == "__main__":
    ajustar_valores()
