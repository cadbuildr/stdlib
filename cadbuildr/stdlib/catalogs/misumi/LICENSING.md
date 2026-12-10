# MISUMI catalog: data and licensing policy

MISUMI is a trademark of its owner. This catalog is independent and
unaffiliated: it lets a user turn a MISUMI part number they configured into
parametric geometry and a BOM line.

## What we store

- The **part-number grammar** of each modelled family (type codes, the
  published diameter list, length step and span), read from the public
  Economy Series catalogue page cited in `Family.sources`.
- No SKU list: any number the grammar admits is parsed on demand.

## What we never store

- Prices, lead times, stock, configurator rules beyond the published grammar.
- Descriptions, images, drawings, CAD files (MISUMI CAD downloads require an
  account and accepting its terms; this catalog's STEP policy is `none`).

## Estimated values

Values the source does not give in text (per-diameter length limits, end
chamfers) are listed in `Family.approximated` and in each part's docstring.
