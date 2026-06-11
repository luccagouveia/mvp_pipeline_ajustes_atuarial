from loguru import logger
import subprocess
import os

# Configurar o log
logger.add(
    "logs/integrador_pensionistas.log",
    rotation="1 MB",
    level="INFO",
    format="{time} | {level} | {message}"
)

# Caminho da pasta de scripts
scripts_path = "scripts/scripts_pensionistas"

# ✅ ORDEM FINAL CORRETA DO PIPELINE
scripts = [
    "step01_pensionistas.py",
    "step02_pensionistas.py",
    "step03_pensionistas.py",
    "step04_pensionistas.py",
    "step05_pensionistas.py",
    "step06_pensionistas.py",  # ✅ contribuição
    "step07_pensionistas.py",  # ✅ regras cadastrais
    "step08_pensionistas.py"   # ✅ exportação (gold)
]

# Caminho do Python do ambiente virtual
python_exec = os.path.join(os.environ['VIRTUAL_ENV'], 'Scripts', 'python.exe')

# Execução sequencial
for script in scripts:
    script_path = os.path.join(scripts_path, script)

    logger.info(f"Executando script: {script_path}")
    print(f"▶️ Executando: {script}")

    try:
        subprocess.run([python_exec, script_path], check=True)

        logger.info(f"Script {script} executado com sucesso.")
        print(f"✅ Script {script} executado com sucesso.\n")

    except subprocess.CalledProcessError as e:
        logger.error(f"Erro ao executar {script}: {e}")
        print(f"❌ Erro ao executar {script}: {e}")
        break