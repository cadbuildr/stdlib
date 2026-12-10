"""goBILDA SKU tables (part number -> family parameters).

Only facts the vendor publishes on the listed pages: part numbers, hole
counts, lengths, plate sizes, bores, NEMA sizes and per-SKU weights. No
prices, stock, descriptions or images. Part numbers are facts that identify
a product; they are used here to let a user map their own order to geometry.
"""

from __future__ import annotations

from typing import Dict, List

from ..core import SkuRow, Vendor

VENDOR = Vendor(
    id="gobilda",
    name="goBILDA",
    homepage="https://www.gobilda.com",
    data_policy=(
        "Geometry from published pages and drawings and from measurements of the "
        "vendor STEP files (source per family); the STEP files are never committed "
        "or redistributed. Stored: part numbers, sizes, measured dimensions, published "
        "weights. Never stored: prices, stock, copy, images, CAD files."
    ),
    licensing="cadbuildr/stdlib/catalogs/gobilda/LICENSING.md",
    step="user-download",
)

CHANNEL_HOLES = list(range(1, 19)) + [21, 25, 29, 33, 37, 41, 45, 49]

#: series -> (title, width, height, hole counts, listing page)
CHANNEL_SERIES = {
    "1120": (
        "U-Channel",
        48.0,
        48.0,
        CHANNEL_HOLES,
        "https://www.gobilda.com/1120-series-u-channel/",
    ),
    "1121": (
        "Low-Side U-Channel",
        48.0,
        12.0,
        CHANNEL_HOLES,
        "https://www.gobilda.com/1121-series-low-side-u-channel/",
    ),
    "1143": (
        "Mini Low-Side U-Channel",
        32.0,
        12.0,
        list(range(1, 18)),
        "https://www.gobilda.com/1143-series-mini-low-side-u-channel/",
    ),
}

#: Weights published on single-SKU pages (g).
CHANNEL_MASS_G = {"1120-0001-0048": 35.0}


def channel_rows() -> List[SkuRow]:
    rows = []
    for series, (title, width, height, counts, url) in CHANNEL_SERIES.items():
        for n in counts:
            length = 24 * (n + 1)
            sku = f"{series}-{n:04d}-{length:04d}"
            rows.append(
                SkuRow(
                    vendor="gobilda",
                    family="channel",
                    sku=sku,
                    title=f"{series} Series {title} ({n} hole, {length} mm)",
                    params={
                        "series": series,
                        "holes": n,
                        "length": float(length),
                        "width": width,
                        "height": height,
                    },
                    url=url,
                    mass_g=CHANNEL_MASS_G.get(sku),
                )
            )
    return rows


GRID_PLATES_URL = "https://www.gobilda.com/grid-plates"
#: series -> (title, material, thickness or None when unpublished, sizes in holes)
GRID_PLATE_SERIES = {
    "1116": (
        "Grid Plate",
        "aluminium",
        None,
        [
            (3, 5),
            (5, 5),
            (5, 7),
            (5, 9),
            (5, 11),
            (5, 17),
            (7, 7),
            (7, 11),
            (11, 29),
            (17, 29),
            (29, 53),
        ],
    ),
    "1117": (
        "Clear Polycarbonate Grid Plate",
        "polycarbonate",
        1.5,
        [(5, 44), (11, 44), (27, 44)],
    ),
    "1127": (
        "Black Polycarbonate Grid Plate",
        "polycarbonate",
        1.5,
        [(5, 44), (11, 44), (27, 44)],
    ),
}
#: Our assumption for the aluminium plates (see the family's ``approximated``).
ALUMINIUM_PLATE_T = 2.5


def grid_plate_rows() -> List[SkuRow]:
    rows = []
    for series, (title, material, thickness, sizes) in GRID_PLATE_SERIES.items():
        for nx, ny in sizes:
            w, h = nx * 8, ny * 8
            rows.append(
                SkuRow(
                    vendor="gobilda",
                    family="grid_plate",
                    sku=f"{series}-{w:04d}-{h:04d}",
                    title=f"{series} Series {title} ({nx}x{ny} hole, {w}x{h} mm)",
                    params={
                        "series": series,
                        "holes_x": nx,
                        "holes_y": ny,
                        "thickness": thickness or ALUMINIUM_PLATE_T,
                        "material": material,
                    },
                    url=GRID_PLATES_URL,
                )
            )
    return rows


#: Sonic hubs: sku -> (bore kind, bore size, page)
SONIC_HUBS = {
    "1309-0016-4008": (
        "rex",
        8.0,
        "https://www.gobilda.com/1309-series-sonic-hub-8mm-rex-bore/",
    ),
    "1309-0016-0008": (
        "round",
        8.0,
        "https://www.gobilda.com/1309-series-sonic-hub-8mm-bore/",
    ),
    "1309-0016-1006": (
        "d",
        6.0,
        "https://www.gobilda.com/1309-series-sonic-hub-6mm-d-bore/",
    ),
}
SONIC_HUB_MASS_G = 14.0


def hub_rows() -> List[SkuRow]:
    names = {"rex": "REX ", "round": "Round ", "d": "D-"}
    return [
        SkuRow(
            vendor="gobilda",
            family="sonic_hub",
            sku=sku,
            title=f"1309 Series Sonic Hub ({size:g}mm {names[kind]}Bore)",
            params={"bore": kind, "bore_d": size},
            url=url,
            mass_g=SONIC_HUB_MASS_G,
        )
        for sku, (kind, size, url) in SONIC_HUBS.items()
    ]


MOTOR_MOUNTS_URL = "https://www.gobilda.com/motor-mounts"
#: NEMA stepper face-tapped mounts: sku -> NEMA frame. NEMA 23
#: (1700-0016-0023) is listed by the vendor but not modelled: its 38.1 mm
#: pilot does not leave room for our reading of the goBILDA patterns.
NEMA_MOUNTS = {
    "1700-0016-0008": "NEMA8",
    "1700-0016-0011": "NEMA11",
    "1700-0016-0014": "NEMA14",
    "1700-0016-0017": "NEMA17",
}
NEMA_MOUNT_MASS_G = {"1700-0016-0017": 10.0}


def nema_mount_rows() -> List[SkuRow]:
    return [
        SkuRow(
            vendor="gobilda",
            family="nema_mount",
            sku=sku,
            title=f"1700 Series Face Tapped Stepper Motor Mount ({frame[:4]} {frame[4:]})",
            params={"frame": frame},
            url=MOTOR_MOUNTS_URL,
            mass_g=NEMA_MOUNT_MASS_G.get(sku),
        )
        for sku, frame in NEMA_MOUNTS.items()
    ]


def table(rows: List[SkuRow]) -> Dict[str, Dict]:
    """``{sku: params}`` for a template's ``OneOf[...]``."""
    return {r.sku: dict(r.params) for r in rows}
