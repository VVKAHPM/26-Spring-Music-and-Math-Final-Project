"""Write all built-in presets to data/scl/ as .scl files."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.tuning import write_scl
from src.tuning.presets import PRESETS


def main() -> int:
    out_dir = Path(__file__).resolve().parent.parent / "data" / "scl"
    out_dir.mkdir(parents=True, exist_ok=True)

    for name, factory in PRESETS.items():
        tuning = factory()
        path = out_dir / f"{name}.scl"
        write_scl(tuning, path)
        print(f"wrote {path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
