"""python -m cadbuildr.stdlib.catalogs {manifest [vendor] | lookup <sku> | select <cond>... [--vendor V] [--family F] [--sort KEY]}

    select "peak_torque_nm>=40" "mass_kg<=1.5" "bus==EtherCAT" --sort mass_kg
"""

from __future__ import annotations

import json
import sys

from . import lookup, select, vendor_manifest


def _select(args) -> list:
    conds, opts, it = [], {}, iter(args)
    for a in it:
        if a in ("--vendor", "--family", "--sort"):
            opts[a[2:]] = next(it, None)
        else:
            conds.append(a)
    return [
        {**r.to_json(), "key": r.key}
        for r in select(*conds, **{k: v for k, v in opts.items() if v})
    ]


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] not in ("manifest", "lookup", "select"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    if args[0] == "manifest":
        doc = vendor_manifest(args[1] if len(args) > 1 else None)
    elif args[0] == "select":
        doc = _select(args[1:])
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
