"""``part`` / ``assembly`` for the sub-libraries stdlib absorbed: their items get
the ids ``stdlib.catalogs:<ClassName>``, ``stdlib.drives:<ClassName>`` and
``stdlib.piping:<ClassName>``.

Foundation derives an item id from the ``cadbuildr.libraries`` entry point
that covers its module. Those entry points exist in an installed wheel, but
not in a source-tree test run or a web-archive load, where every module here would
fall back to ``stdlib`` and mix with stdlib's own ``stdlib:<ClassName>`` items.
An explicit id is the same everywhere. stdlib's own items keep their ids.
"""

from __future__ import annotations

from typing import Any

from cadbuildr.foundation.library import assembly as _assembly
from cadbuildr.foundation.library import part as _part


def _scoped(decorator: Any, sub: str) -> Any:
    def wrapper(_cls: Any = None, **kwargs: Any) -> Any:
        def apply(cls: Any) -> Any:
            kwargs.setdefault("id", f"stdlib.{sub}:{cls.__name__}")
            return decorator(**kwargs)(cls)

        return apply(_cls) if _cls is not None else apply

    return wrapper


catalogs_part = _scoped(_part, "catalogs")
catalogs_assembly = _scoped(_assembly, "catalogs")
drives_part = _scoped(_part, "drives")
drives_assembly = _scoped(_assembly, "drives")
piping_part = _scoped(_part, "piping")
piping_assembly = _scoped(_assembly, "piping")
