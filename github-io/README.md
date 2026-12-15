# cadbuildr-stdlib — showcase site

A live, browsable catalogue of the CADbuildr standard library. The entire UI is
generated from the Python catalogue manifest (`cadbuildr.stdlib.catalog`), so
**adding a part needs no changes here** — it appears automatically.

How it works: the grid is built from `public/catalog.json` (a static dump of
`get_catalog_manifest()`) and shows a pre-rendered PNG per part from
`public/thumbnails/` — so it paints instantly and uses **no WebGL contexts**.
Clicking a part opens a configurator drawer with a single live R3F viewer that
boots Pyodide, installs `cadbuildr-foundation` + the `cadbuildr-stdlib` wheel, and
renders the configured part via kernel-api (`@cadbuildr/sdk-react`).

## Regenerating thumbnails + catalog.json

Thumbnails are committed (build artifacts checked in on purpose). To refresh them
after adding/changing parts, run a kernel-api locally and use the capture page,
which renders every part in one real R3F scene and writes the PNGs:

```bash
# 1. run a local CADbuildr kernel API (no auth)
# 2. dump the static manifest:
python -c "import json; from cadbuildr.stdlib.catalog import get_catalog_manifest; \
  open('public/catalog.json','w').write(json.dumps(get_catalog_manifest()))"
# 3. dev server with a dummy session token + local kernel (see .env.local), then
#    open /capture.html and run  window.__captureAll()  in the console.
```

## Local dev

```bash
cd ..              # the cadbuildr-stdlib package root
uv build           # build the wheel
cd github-io
npm run sync-stdlib-wheel   # stage the wheel into public/local-stdlib/
npm install
npm run dev        # http://localhost:3009
```

Create a gitignored `.env.local` with an SDK key whose allowed origin includes
`localhost:3009`:

```
VITE_CADBUILDR_SDK_KEY_ID=<publishable keyId>
# Optional: override the project the key is scoped to (defaults to "stdlib")
# VITE_CADBUILDR_PROJECT_KEY=<project>
```

## Deploy

`.github/workflows/deploy-pages.yml` builds the wheel, stages it and builds the
Vite site with relative URLs, so the same files work under `/stdlib/` on
GitHub Pages and at the root of <https://cadbuildr--stdlib.cadbuildr.io>.

- GitHub Pages gets the build as a Pages artifact.
- The build is also pushed to the `gh-pages` branch. `pyproject.toml` names
  that branch in `[tool.cadbuildr.project.site]`, and the CADbuildr site host
  publishes it on `cadbuildr.io`.

The page installs Foundation 0.4.2 from its wasm wheel (Foundation 0.4+ has a
compiled core, so PyPI has no wheel a browser can install); see `src/site.ts`.

SDK key: set the repo secret `CADBUILDR_SDK_KEY_ID` to a key whose allowed
origin is `https://cadbuildr.github.io` and whose allowed projects include
`stdlib`. The key is used on GitHub Pages only: kernel-api serves the
`cadbuildr.io` site without one.
