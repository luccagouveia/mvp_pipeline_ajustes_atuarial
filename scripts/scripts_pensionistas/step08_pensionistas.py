import pandas as pd
import os

# Caminho baseado no diretório atual do script
base_dir = os.path.dirname(os.path.abspath(__file__))

# ✅ CAMINHO CORRIGIDO (step07 AGORA É A FONTE)
input_parquet_path = os.path.join(
    base_dir,
    "..",
    "..",
    ".silver",
    ".silver_pensionistas",
    "step07_pensionistas.parquet"
)

# Caminho de saída
output_excel_path = os.path.join(
    base_dir,
    "..",
    "..",
    "gold",
    "pensionistas_final.xlsx"
)

def exportar_para_excel():

    # =========================================================
    # ✅ VALIDAR EXISTÊNCIA DO INPUT
    # =========================================================
    if not os.path.exists(input_parquet_path):
        raise FileNotFoundError(f"Arquivo não encontrado: {input_parquet_path}")

    # Ler Parquet
    df = pd.read_parquet(input_parquet_path)

    # Contagem original
    total_original = len(df)

    # =========================================================
    # ✅ LIMPEZA DE COLUNAS AUXILIARES
    # =========================================================
    df = df.drop(columns=["idade_pensionista"], errors='ignore')

    # =========================================================
    # ✅ EXPORTAÇÃO
    # =========================================================
    df.to_excel(output_excel_path, index=False, engine='openpyxl')

    # =========================================================
    # ✅ VALIDAÇÃO PÓS EXPORT
    # =========================================================
    df_exportado = pd.read_excel(output_excel_path, engine='openpyxl')

    total_exportado = len(df_exportado)
    colunas_exportadas = df_exportado.columns.tolist()
    total_colunas = len(colunas_exportadas)

    # =========================================================
    # ✅ LOG
    # =========================================================
    print(f"✅ Total de registros no arquivo original: {total_original}")
    print(f"✅ Total de registros no arquivo exportado: {total_exportado}")
    print(f"📊 Total de colunas exportadas: {total_colunas}")
    print(f"📝 Colunas exportadas: {colunas_exportadas}")
    print(f"📁 Arquivo exportado com sucesso para: {output_excel_path}")

# Execução direta
if __name__ == "__main__":
    exportar_para_excel()