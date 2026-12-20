"""Write the generated FastAPI OpenAPI document to docs/openapi.json.

Usage:
    cd backend && .venv/bin/python -m app.scripts.export_openapi
"""

from __future__ import annotations

import json
from pathlib import Path

from app.main import app

ROOT = Path(__file__).resolve().parents[3]


def main() -> None:
    document = app.openapi()
    target = ROOT / "docs" / "openapi.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {target} ({len(document['paths'])} paths)")


if __name__ == "__main__":
    main()
