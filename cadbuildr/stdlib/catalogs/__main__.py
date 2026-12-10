"""python -m cadbuildr.stdlib.catalogs {manifest [vendor] | lookup <sku>}"""

from __future__ import annotations

import json
import sys

from . import lookup, vendor_manifest


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] not in ("manifest", "lookup"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    if args[0] == "manifest":
        doc = vendor_manifest(args[1] if len(args) > 1 else None)
    else:
        if len(args) < 2:
            print("lookup needs a part number", file=sys.stderr)
            return 2
        doc = lookup(args[1]).to_json()
    json.dump(doc, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
