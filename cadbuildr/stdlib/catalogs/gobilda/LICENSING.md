# goBILDA catalog: data and licensing policy

goBILDA is a trademark of its owner. This catalog is an independent,
unaffiliated model of goBILDA products so CADbuildr users can design with
parts they buy from the vendor.

## Where the numbers come from

- **Published pages and drawings**: part numbers, hole counts, lengths, sizes,
  bores, weights and the dimensioned drawings / spec sheets linked from each
  product page.
- **Measurements of the vendor's STEP files**: dimensions MAY be measured from
  goBILDA's STEP downloads (`https://www.gobilda.com/content/step_files/<sku>.zip`).
  Each measured value cites its source file in the class docstring and in
  `Family.sources`; the Sonic Hub sections in `_hub_profiles.py` say which
  file and which planes they were measured on.

Every value we could not publish-cite or measure is listed in the class
docstring under `Estimated:` and in `Family.approximated`
(`python -m cadbuildr.stdlib.catalogs manifest gobilda`).

## What is never committed or redistributed

- **The STEP files themselves** (and any other vendor CAD: STL, drawings,
  images). They stay out of git and are only ever cached on the user's own
  machine: in a scratch directory while measuring, or in the user cache via
  `store_step` / `download_step(accept_vendor_terms=True)`
  (`~/.cache/cadbuildr/catalogs/gobilda/`). A test fails if a CAD file
  appears in the package.
- Prices, stock and other commercial data; product descriptions and marketing
  copy; images.

A part built with `use_vendor_step=True` embeds the user's cached STEP in their
own DAG: it is for their own use and must not be published.

## Trademarks

"goBILDA" and series names appear only to identify the products (nominative
use). The parametric models are our own code; they follow the measured and
published dimensions, but verify critical dimensions against the physical
part.

## Changing this catalog

- Add a SKU: a row in `skus.py`, with the listing page as `url`.
- Add or refine a family: cite each page or STEP file a value comes from;
  list every unverified value under `Estimated:`; never add the vendor file.
