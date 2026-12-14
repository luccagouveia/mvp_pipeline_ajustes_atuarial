import os
import pandas as pd

input_path = ".silver/.silver_aposentados/step06_aposentados.parquet"
output_path = ".silver/.silver_aposentados/step07_aposentados.parquet"

def ajustar_gerais():
    df = pd.read_parquet(input_path)
    total_original = len(df)

    df["CO_PODER"] = pd.to_numeric(df["CO_PODER"], errors="coerce").astype("Int64")
    df["CO_TIPO_PODER"] = pd.to_numeric(df["CO_TIPO_PODER"], errors="coerce").astype("Int64")

    # Ajuste CO_PODER com base no NO_ORGAO
    cond_tcm = df["NO_ORGAO"] == "TRIBUNAL DE CONTAS DO MUNICIPIO DE SAO PAULO"
    cond_camara = df["NO_ORGAO"] == "Câmara Municipal de São Paulo"
    cond_demais = ~(cond_tcm | cond_camara)

    df.loc[cond_tcm, "CO_PODER"] = 5
    df.loc[cond_camara, "CO_PODER"] = 2
    df.loc[cond_demais, "CO_PODER"] = 1

    # Ajuste CO_TIPO_PODER com base no NO_ORGAO
    cond_prefeitura = df["NO_ORGAO"] == "PREFEITURA DO MUNICIPIO DE SAO PAULO"
    cond_tipo_1 = cond_prefeitura | cond_camara | cond_tcm
    cond_tipo_2 = ~cond_tipo_1

    df.loc[cond_tipo_1, "CO_TIPO_PODER"] = 1
    df.loc[cond_tipo_2, "CO_TIPO_PODER"] = 2

    # Ajuste CO_TIPO_APOSENTADORIA em branco (4 se inválido/condição 2; 2 nos demais casos)
    tipo_apos_num = pd.to_numeric(df["CO_TIPO_APOSENTADORIA"], errors="coerce")
    cond_apos_num = pd.to_numeric(df["CO_CONDICAO_APOSENTADO"], errors="coerce")

    cond_vazio = tipo_apos_num.isna()
    cond_invalido = cond_vazio & (cond_apos_num == 2)
    cond_outros = cond_vazio & (cond_apos_num != 2)

    tipo_apos_num.loc[cond_invalido] = 4
    tipo_apos_num.loc[cond_outros] = 2
    df["CO_TIPO_APOSENTADORIA"] = tipo_apos_num.astype("Int64")

    # Ajuste CO_EST_CIVIL_APOSENTADO em branco -> 1 (Solteiro)
    est_civil_num = pd.to_numeric(df["CO_EST_CIVIL_APOSENTADO"], errors="coerce")
    ajustes_est_civil = int(est_civil_num.isna().sum())
    df["CO_EST_CIVIL_APOSENTADO"] = est_civil_num.fillna(1).astype("Int64")

    df.to_parquet(output_path, index=False)

    print("Ajustes realizados:")
    print(" - CO_PODER ajustado:")
    print(f"    - TCM (5): {int(cond_tcm.sum())}")
    print(f"    - Câmara (2): {int(cond_camara.sum())}")
    print(f"    - Demais (1): {int(cond_demais.sum())}")
    print(" - CO_TIPO_PODER ajustado:")
    print(f"    - Prefeitura, Câmara e TCM (1): {int(cond_tipo_1.sum())}")
    print(f"    - Demais (2): {int(cond_tipo_2.sum())}")
    print(" - CO_TIPO_APOSENTADORIA ajustado:")
    print(f"    - Condição 2 (Inválido) -> 4: {int(cond_invalido.sum())}")
    print(f"    - Demais -> 2: {int(cond_outros.sum())}")
    print(f" - CO_EST_CIVIL_APOSENTADO preenchido (1 - Solteiro): {ajustes_est_civil}")
    print(f"\n✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo ajustado: {len(df)}")
    print(f"📁 Arquivo salvo em: {output_path}")

if __name__ == "__main__":
    ajustar_gerais()
