from datetime import datetime
from pathlib import Path
import sys

import numpy as np
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import load_config, resolve_path


def executar():
    cfg = load_config()
    data_base = datetime.strptime(cfg["competencia"]["data_base"], "%d/%m/%Y")
    maioridade = int(cfg["parametros_atuariais"]["idade_maioridade_pensao"])

    silver_dir = resolve_path(cfg["caminhos"]["silver_dir"], ".silver_pensionistas")
    caminho_entrada = silver_dir / "step06_pensionistas.parquet"
    caminho_saida = silver_dir / "step07_pensionistas.parquet"

    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    df = pd.read_parquet(caminho_entrada)
    total_entrada = len(df)

    df["CO_TIPO_RELACAO"] = pd.to_numeric(df["CO_TIPO_RELACAO"], errors="coerce")
    qtde_relacao_antes = int(df["CO_TIPO_RELACAO"].isna().sum())
    df["CO_TIPO_RELACAO"] = df["CO_TIPO_RELACAO"].fillna(6).astype(int)

    df["CO_CONDICAO"] = np.where(df["CO_TIPO_RELACAO"] == 3, 2, 1)

    dt_nasc = pd.to_datetime(df["DT_NASC_PENSIONISTA"], format="%d/%m/%Y", errors="coerce")
    mask_nat = dt_nasc.isna() & df["DT_NASC_PENSIONISTA"].notna()
    if mask_nat.any():
        dt_nasc.loc[mask_nat] = pd.to_datetime(df.loc[mask_nat, "DT_NASC_PENSIONISTA"], errors="coerce")

    df["idade_pensionista"] = dt_nasc.apply(
        lambda x: data_base.year - x.year - ((data_base.month, data_base.day) < (x.month, x.day))
        if pd.notnull(x)
        else None
    )

    eh_filho_invalido = (df["CO_TIPO_RELACAO"] == 3) | (df["CO_CONDICAO"] == 2)
    eh_menor_maioridade = df["idade_pensionista"].notna() & (df["idade_pensionista"] < maioridade)

    df["CO_DURACAO"] = np.where((~eh_filho_invalido) & eh_menor_maioridade, 2, 1)

    df["NU_TEMPO_DURACAO"] = np.where(
        df["CO_DURACAO"] == 2,
        np.maximum(maioridade - df["idade_pensionista"].fillna(maioridade), 0),
        0,
    ).astype(int)

    qtde_temporarios = int((df["CO_DURACAO"] == 2).sum())

    df.to_parquet(caminho_saida, index=False)

    print("🔧 AJUSTES REALIZADOS")
    print(f"1. CO_TIPO_RELACAO ajustado: {qtde_relacao_antes} registros preenchidos.")
    print(f"2. CO_CONDICAO distribuída (Inválidos: {int((df['CO_CONDICAO'] == 2).sum())}).")
    print(
        f"3. CO_DURACAO calculada (Temporários: {qtde_temporarios} | Vitalícios: {int((df['CO_DURACAO'] == 1).sum())})."
    )
    print(f"4. NU_TEMPO_DURACAO preenchido (0 para vitalícios, anos até {maioridade} para temporários).")
    print(f"\n✅ Total de entrada: {total_entrada}")
    print(f"📁 Arquivo salvo em: {caminho_saida}")


if __name__ == "__main__":
    executar()
