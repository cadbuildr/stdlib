"""Write what the site is built from, out of the part catalogue.

Run from the repository root with a Python that has this package installed:

    python github-io/scripts/examples.py

- github-io/public/catalog.json: the catalogue the grid is drawn from.
- github-io/.examples/<id>.py: one file per part, at its default
  configuration. `cadbuildr artifact build` turns each into the mesh, GLB,
  STEP and thumbnail the page shows.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from cadbuildr.stdlib.catalog import get_catalog_manifest

SITE = Path(__file__).resolve().parents[1]


def default_config(entry: dict) -> dict:
    """Each parameter's default, overlaid with the entry's example (as the page does)."""
    config = {p["name"]: p["default"] for p in entry["params"] if "default" in p}
    return {**config, **entry["example_config"]}


def main() -> None:
    entries = get_catalog_manifest()
    (SITE / "public").mkdir(exist_ok=True)
    (SITE / "public" / "catalog.json").write_text(json.dumps(entries))
    out = SITE / ".examples"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    for entry in entries:
        (out / f"{entry['id']}.py").write_text(
            f"from cadbuildr.foundation import show\n"
            f"from {entry['module']} import {entry['cls']}\n\n"
            f"show({entry['cls']}(**{default_config(entry)!r}))\n"
        )
    print(f"Wrote {len(entries)} parts to github-io/.examples/ and public/catalog.json")


if __name__ == "__main__":
    main()
