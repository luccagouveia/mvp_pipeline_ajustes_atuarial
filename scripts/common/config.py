"""Carregamento de configuração e resolução de caminhos do projeto."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH: Path = PROJECT_ROOT / "config" / "pipeline_config.json"


def get_project_root() -> Path:
    """Retorna a raiz do projeto, permitindo override via PIPELINE_ROOT para testes."""
    env_root = os.environ.get("PIPELINE_ROOT")
    if env_root:
        return Path(env_root).resolve()
    return PROJECT_ROOT


def load_config(config_path: Path | str | None = None) -> dict[str, Any]:
    """Carrega o arquivo JSON de configuração do pipeline."""
    if config_path is None:
        env_cfg = os.environ.get("PIPELINE_CONFIG")
        path = Path(env_cfg) if env_cfg else DEFAULT_CONFIG_PATH
    else:
        path = Path(config_path)

    if not path.exists():
        raise FileNotFoundError(f"Arquivo de configuração não encontrado: {path}")

    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def resolve_path(*parts: str | Path) -> Path:
    """Resolve um caminho relativo à raiz ativa do projeto."""
    return get_project_root().joinpath(*parts)
