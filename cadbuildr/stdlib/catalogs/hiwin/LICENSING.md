# HIWIN catalog: data and licensing policy

HIWIN is a trademark of its owner. This catalog is independent and
unaffiliated.

## What we store

- Dimensions from the **public MG series catalogue dimension table**
  (H, H1, N, W, B, C, L1, L, block thread, WR, HR, D, h, d, P, E, rail bolt)
  for MGN 7 / 9 / 12 / 15, cited in `Family.sources`.
- The published **model-code grammar** (size, block type, blocks per rail,
  rail length, preload / precision / material options). Codes are parsed on
  demand; no SKU list is kept.

## What we never store

- Prices, copy, images, drawings, CAD files. Vendor STEP follows the
  library's user-cache policy (`store_step`), never committed or
  redistributed.

## Estimated values

Listed in `Family.approximated` and each part's docstring (end-cap outline,
tap drill, rail end distance at the far end, accepted rail length span).
