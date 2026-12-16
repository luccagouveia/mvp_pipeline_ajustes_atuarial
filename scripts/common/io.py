"""Funções compartilhadas de leitura, padronização e exportação de dados."""

from __future__ import annotations

import glob
import os
from pathlib import Path
from typing import Iterable

import pandas as pd


def encontrar_arquivo_mais_recente(padroes: Iterable[str | Path]) -> Path | None:
    """Retorna o arquivo mais recente (por mtime) entre um conjunto de padrões glob."""
    candidatos: list[str] = []
    for padrao in padroes:
        candidatos.extend(glob.glob(str(padrao)))
    if not candidatos:
        return None
    return Path(max(candidatos, key=os.path.getmtime))


def padronizar_colunas_texto_parquet(df: pd.DataFrame) -> pd.DataFrame:
    """Converte colunas object/string com tipos mistos para pandas string antes de gravar Parquet."""
    df_out = df.copy()
    for col in df_out.select_dtypes(include=["object", "string"]).columns:
        df_out[col] = df_out[col].where(df_out[col].isna(), df_out[col].astype(str)).astype("string")
    return df_out


def exportar_para_excel(
    input_parquet_path: Path | str,
    output_excel_path: Path | str,
    colunas_auxiliares: Iterable[str] = (),
) -> tuple[int, int, list[str]]:
    """Lê Parquet da camada silver, remove colunas auxiliares e exporta para Excel na camada gold."""
    input_path = Path(input_parquet_path)
    output_path = Path(output_excel_path)

    if not input_path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(input_path)
    total_original = len(df)

    cols_to_drop = list(colunas_auxiliares)
    if cols_to_drop:
        df = df.drop(columns=cols_to_drop, errors="ignore")

    df.to_excel(output_path, index=False, engine="openpyxl")

    df_exportado = pd.read_excel(output_path, engine="openpyxl")
    total_exportado = len(df_exportado)
    colunas_exportadas = df_exportado.columns.tolist()

    print(f"✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo exportado: {total_exportado}")
    print(f"📊 Total de colunas exportadas: {len(colunas_exportadas)}")
    print(f"📝 Colunas exportadas: {colunas_exportadas}")
    print(f"📁 Arquivo exportado com sucesso para: {output_path}")

    return total_original, total_exportado, colunas_exportadas
