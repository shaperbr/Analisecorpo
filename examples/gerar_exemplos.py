"""Roda o pipeline completo em silhuetas sintéticas, sem usar foto de ninguém.

    python examples/gerar_exemplos.py

Gera em ``examples/saida``: as "fotos" sintéticas, as sessões em JSON, o
relatório em Markdown e a imagem de sobreposição antes/depois.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analisecorpo.cli import main  # noqa: E402

if __name__ == "__main__":
    saida = sys.argv[1] if len(sys.argv) > 1 else "examples/saida"
    raise SystemExit(main(["demo", "--saida", saida]))
