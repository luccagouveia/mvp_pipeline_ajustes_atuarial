"""Orquestrador compartilhado de execução sequencial dos steps."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Iterable

from loguru import logger

from .config import PROJECT_ROOT, get_project_root, resolve_path


def executar_pipeline(
    nome_pipeline: str,
    scripts_dir: str,
    steps: Iterable[str],
    log_filename: str,
) -> bool:
    """Executa sequencialmente os scripts de um pipeline usando o mesmo interpretador Python."""
    workspace_root = get_project_root()
    logs_dir = resolve_path("logs")
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / log_filename

    logger.remove()
    logger.add(sys.stderr, level="INFO", format="{time:HH:mm:ss} | {level} | {message}")
    logger.add(
        str(log_path),
        rotation="1 MB",
        level="INFO",
        format="{time} | {level} | {message}",
        encoding="utf-8",
    )

    python_exec = sys.executable
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    logger.info(f"Iniciando pipeline '{nome_pipeline}' (workspace={workspace_root})")

    for step in steps:
        script_path: Path = PROJECT_ROOT / scripts_dir / step
        if not script_path.exists():
            logger.error(f"Script não encontrado: {script_path}")
            return False

        logger.info(f"Executando script: {script_path.relative_to(PROJECT_ROOT)}")
        print(f"▶️ Executando: {step}")

        result = subprocess.run(
            [python_exec, str(script_path)],
            cwd=str(PROJECT_ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        if result.stdout:
            for line in result.stdout.splitlines():
                print(line)
                logger.info(f"[{step}] {line}")

        if result.stderr:
            for line in result.stderr.splitlines():
                print(line, file=sys.stderr)
                logger.warning(f"[{step} stderr] {line}")

        if result.returncode != 0:
            logger.error(f"Erro ao executar {step} (código {result.returncode})")
            print(f"❌ Erro ao executar {step} (código {result.returncode})")
            return False

        logger.info(f"Script {step} executado com sucesso.")
        print(f"✅ Script {step} executado com sucesso.\n")

    logger.info(f"Pipeline '{nome_pipeline}' concluído com sucesso.")
    return True
