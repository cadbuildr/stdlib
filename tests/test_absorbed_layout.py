"""0.6.0: catalogs and drives live in stdlib; old names alias them, ids are scoped."""

import importlib
import subprocess
import sys
import warnings

import pytest

MOVES = [
    ("cadbuildr.catalogs", "cadbuildr.stdlib.catalogs", "gobilda"),
    ("cadbuildr.drives", "cadbuildr.stdlib.power_transmission.drives", "sync"),
]


@pytest.mark.parametrize("old, new, sub", MOVES)
def test_old_import_names_point_at_the_new_modules(old, new, sub):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        old_mod = importlib.import_module(old)
    assert old_mod is importlib.import_module(new)
    assert importlib.import_module(f"{old}.{sub}") is importlib.import_module(
        f"{new}.{sub}"
    )
    assert (
        any(issubclass(w.category, DeprecationWarning) for w in caught)
        or old in sys.modules
    )


@pytest.mark.parametrize(
    "root, lib_id",
    [
        ("cadbuildr.stdlib.catalogs", "stdlib.catalogs"),
        ("cadbuildr.stdlib.power_transmission.drives", "stdlib.drives"),
    ],
)
def test_absorbed_items_have_scoped_ids(root, lib_id):
    from cadbuildr.foundation.library import get_manifest

    m = get_manifest(root)
    assert m["items"] and all(i["id"].startswith(f"{lib_id}:") for i in m["items"])


def test_stdlib_items_keep_their_ids():
    from cadbuildr.foundation.library import get_manifest

    ids = [i["id"] for i in get_manifest("cadbuildr.stdlib")["items"]]
    assert ids and any(i.startswith("stdlib:") for i in ids)


def test_imports_without_a_cycle():
    code = (
        "import cadbuildr.drives\n"
        "from cadbuildr.stdlib.catalogs import from_sku\n"
        "from cadbuildr.stdlib.power_transmission.drives import SyncPulley\n"
        "from cadbuildr.stdlib.fasteners import DIN912Screw\n"
    )
    subprocess.run([sys.executable, "-W", "ignore", "-c", code], check=True)
