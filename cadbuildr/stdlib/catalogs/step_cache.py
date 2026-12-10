"""Optional vendor STEP geometry, cached in the USER's cache directory.

Vendor CAD files are the vendor's copyrighted work. This library never ships,
commits or redistributes them, and never downloads one on its own:

* the user gets the file from the vendor (accepting the vendor's terms) and
  either hands it over with :func:`store_step`, or calls :func:`download_step`
  with the URL and ``accept_vendor_terms=True``;
* it lands in ``<user cache>/cadbuildr/catalogs/<vendor>/<sku>.step``
  (``CADBUILDR_CATALOGS_CACHE`` overrides the root) — outside any project
  folder, so it is not committed by accident;
* :func:`vendor_step` turns a cached file into a foundation ``ImportStep``
  (family parts do it when built with ``use_vendor_step=True``).

The DAG of a part built that way embeds the STEP text (``ImportStep`` is
self-contained), so such a model is for the user's own use: do not publish
it. The parametric template (the default) is always safe to share.
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any, Optional

from .core import CatalogError, lookup, vendor

__all__ = [
    "StepNotCached",
    "StepPolicyError",
    "cache_dir",
    "cached_step_path",
    "download_step",
    "store_step",
    "vendor_step",
]

ENV_CACHE = "CADBUILDR_CATALOGS_CACHE"


class StepNotCached(CatalogError, FileNotFoundError):
    """``use_vendor_step=True`` but the vendor STEP is not in the user cache."""


class StepPolicyError(CatalogError, PermissionError):
    """The vendor's policy (or the caller) does not allow this STEP use."""


def cache_dir() -> Path:
    """Root of the vendor-STEP cache (created on demand, never in a repo)."""
    env = os.environ.get(ENV_CACHE)
    if env:
        return Path(env).expanduser()
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches"
    elif os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "cadbuildr" / "catalogs"


def _safe(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", name) or name in (".", ".."):
        raise CatalogError(f"not a safe cache name: {name!r}")
    return name


def cached_step_path(vendor_id: str, sku: str) -> Path:
    """Where the STEP of ``sku`` lives in the cache (it may not exist)."""
    vendor(vendor_id)
    return cache_dir() / _safe(vendor_id) / f"{_safe(sku)}.step"


def _check_policy(vendor_id: str) -> None:
    v = vendor(vendor_id)
    if v.step != "user-download":
        raise StepPolicyError(
            f"{v.name}: vendor CAD is not used by this catalog (policy {v.step!r}, "
            f"see {v.licensing}); the parametric template is the only geometry"
        )


def _validated_copy(src: Path, dest: Path) -> Path:
    from cadbuildr.foundation.mixin.import_step_mixin import (
        read_step_source,
        validate_step_text,
    )

    text, label = read_step_source(src)
    validate_step_text(text, label)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".step.part")
    shutil.copyfile(src, tmp)
    os.replace(tmp, dest)
    return dest


def store_step(sku: str, source: Any) -> Path:
    """Put a STEP the user downloaded themselves into the cache.

    ``sku`` is a catalog part number (``"1309-0016-4008"``); ``source`` the
    downloaded file's path. Returns the cache path."""
    row = lookup(sku)
    _check_policy(row.vendor)
    return _validated_copy(
        Path(source).expanduser(), cached_step_path(row.vendor, row.sku)
    )


def download_step(
    sku: str,
    url: Optional[str] = None,
    *,
    accept_vendor_terms: bool = False,
    timeout: float = 30.0,
) -> Path:
    """Download a vendor STEP into the user cache, on the user's request.

    ``url`` is the file link the user copied from the vendor's product page;
    when omitted, the row's published ``cad_url`` (the link printed on that
    page) is used. Nothing here guesses vendor file URLs. ``accept_vendor_terms``
    must be ``True``: the caller confirms the user accepted the vendor's
    terms for their own use of the file."""
    row = lookup(sku)
    if url is None:
        url = row.cad_url
        if not url:
            raise StepPolicyError(
                f"download_step({sku!r}): the catalog has no published CAD link for "
                f"this part; copy it from {row.url} and pass url=..."
            )
    _check_policy(row.vendor)
    if not accept_vendor_terms:
        v = vendor(row.vendor)
        raise StepPolicyError(
            f"download_step({sku!r}): pass accept_vendor_terms=True once the user has "
            f"accepted {v.name}'s terms for the file ({v.homepage}); the file stays in "
            f"their cache ({cache_dir()}) and is never redistributed"
        )
    if not url.lower().startswith("https://"):
        raise StepPolicyError(f"download_step: only https:// URLs, got {url!r}")
    dest = cached_step_path(row.vendor, row.sku)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "download.step"
        request = urllib.request.Request(
            url, headers={"User-Agent": "cadbuildr-catalogs"}
        )
        with urllib.request.urlopen(request, timeout=timeout) as resp, open(
            target, "wb"
        ) as out:
            shutil.copyfileobj(resp, out)
        return _validated_copy(target, dest)


def vendor_step(vendor_id: str, sku: str) -> Any:
    """A foundation ``ImportStep`` of the cached vendor STEP of ``sku``.

    Raises :class:`StepNotCached` (with where to get and put the file) when
    the user has not cached it."""
    _check_policy(vendor_id)
    path = cached_step_path(vendor_id, sku)
    if not path.is_file():
        row = lookup(f"{vendor_id}:{sku}")
        raise StepNotCached(
            f"{vendor(vendor_id).name} {sku}: no vendor STEP in the cache. Download it "
            f"from {row.url} yourself, then cadbuildr.stdlib.catalogs.store_step({sku!r}, "
            f"'<downloaded file>') (it goes to {path}). Or build the parametric "
            "template (use_vendor_step=False), which needs no file."
        )
    from cadbuildr.foundation import ImportStep

    return ImportStep(str(path))


def has_cached_step(vendor_id: str, sku: str) -> bool:
    try:
        return cached_step_path(vendor_id, sku).is_file()
    except CatalogError:
        return False
