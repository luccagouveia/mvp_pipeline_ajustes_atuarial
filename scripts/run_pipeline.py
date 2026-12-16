"""Orquestrador geral para executar todas as massas do pipeline atuarial."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from integrator_aposentados import main as run_aposentados
from integrator_pensionistas import main as run_pensionistas
from integrator_servidor import main as run_servidor

RUNNERS = {
    "servidor": run_servidor,
    "aposentados": run_aposentados,
    "pensionistas": run_pensionistas,
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Executa o pipeline completo de ajustes atuariais (ou massas selecionadas)."
    )
    parser.add_argument(
        "--massa",
        nargs="+",
        choices=list(RUNNERS.keys()),
        default=list(RUNNERS.keys()),
        help="Massas a executar (padrão: servidor aposentados pensionistas).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    for massa in args.massa:
        print(f"\n==================== PIPELINE: {massa.upper()} ====================")
        rc = RUNNERS[massa]()
        if rc != 0:
            print(f"❌ Execução interrompida na massa '{massa}'.")
            return rc
    print("\n✅ Todas as massas selecionadas foram executadas com sucesso.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
