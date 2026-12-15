# cadbuildr-stdlib — showcase site

A live, browsable catalogue of the CADbuildr standard library. The entire UI is
generated from the Python catalogue manifest (`cadbuildr.stdlib.catalog`), so
**adding a part needs no changes here** — it appears automatically.

How it works:

1. **Built when the site is published.** The site workflow reads the
   catalogue, writes one Python file per part at its default configuration,
   and the CADbuildr CLI turns each into a mesh, a GLB, a STEP zip and a
   thumbnail. From the repository root, in an environment that has the
   package installed:

   ```bash
   python github-io/scripts/examples.py        # public/catalog.json + .examples/<id>.py
   cadbuildr artifact build github-io/.examples/*.py -o /tmp/stdlib-built
   python github-io/scripts/site_files.py /tmp/stdlib-built github-io/public/cadbuildr \
     --budget-mb 36 --thumbnails github-io/public/thumbnails
   ```

   The grid is drawn from `catalog.json` and `thumbnails/<id>.png`. Opening a
   part draws its built `mesh.json` and offers the STEP and GLB files. Nothing
   else is downloaded, and none of these files is committed.

   A CADbuildr project site holds 50 MB (10 MB a file), so the last step
   copies the parts smallest first until the budget is used. Every part keeps
   its thumbnail; the largest ones (long threads, springs) have no built mesh.

2. **In the browser, for any other configuration.** Changing a parameter, or
   opening a part without a built mesh, starts Pyodide, installs
   `cadbuildr-foundation` and the `cadbuildr-stdlib` wheel, and renders the
   configured part via kernel-api (`@cadbuildr/sdk-react`).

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
