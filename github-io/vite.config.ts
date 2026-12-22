import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/** Same folder as `LOCAL_STDLIB_URL_SEGMENT` in src/stdlibLocal.ts. */
const LOCAL_STDLIB_URL_SEGMENT = "local-stdlib";

/** The wheel `uv build` writes for the version in ../pyproject.toml; the page gets the name as `__STDLIB_WHEEL_FILE__`. */
const STDLIB_VERSION = /^version\s*=\s*"([^"]+)"/m.exec(fs.readFileSync(path.resolve(__dirname, "..", "pyproject.toml"), "utf8"))?.[1];
if (!STDLIB_VERSION) throw new Error("No version in ../pyproject.toml");
const LOCAL_STDLIB_WHEEL_FILE = `cadbuildr_stdlib-${STDLIB_VERSION}-py3-none-any.whl`;

/** Dev-only: stream the wheel from `../dist/` (run `uv build` in the stdlib package dir). */
function serveLocalStdlibWheelFromDist(): Plugin {
  return {
    name: "serve-local-stdlib-wheel-from-dist",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const pathname = req.url?.split("?")[0] ?? "";
        const tail = `/${LOCAL_STDLIB_URL_SEGMENT}/${LOCAL_STDLIB_WHEEL_FILE}`;
        if (!pathname.endsWith(tail)) {
          next();
          return;
        }
        const wheelPath = path.resolve(__dirname, "..", "dist", LOCAL_STDLIB_WHEEL_FILE);
        if (!fs.existsSync(wheelPath)) {
          res.statusCode = 404;
          res.setHeader("Content-Type", "text/plain; charset=utf-8");
          res.end(
            `Missing stdlib wheel at ${wheelPath}.\nRun: uv build in the Python package directory (parent of github-io/)`
          );
          return;
        }
        res.setHeader("Content-Type", "application/octet-stream");
        fs.createReadStream(wheelPath).pipe(res);
      });
    },
  };
}

/** Build: stop when the wheel the page will ask for is not in `public/`. */
function requireStdlibWheelInPublic(): Plugin {
  return {
    name: "require-stdlib-wheel-in-public",
    apply: "build",
    buildStart() {
      const wheelPath = path.resolve(__dirname, "public", LOCAL_STDLIB_URL_SEGMENT, LOCAL_STDLIB_WHEEL_FILE);
      if (!fs.existsSync(wheelPath) && !process.env.VITE_STDLIB_PACKAGE_WHEEL_URL) {
        this.error(`Missing ${wheelPath}. Run: npm run sync-stdlib-wheel`);
      }
    },
  };
}

export default defineConfig({
  // Relative, so one build is served at a domain root (cadbuildr.io) or under a path (GitHub Pages).
  base: (process.env.VITE_APP_BASE_PATH as string | undefined) ?? "./",
  plugins: [react(), serveLocalStdlibWheelFromDist(), requireStdlibWheelInPublic()],
  define: { __STDLIB_WHEEL_FILE__: JSON.stringify(LOCAL_STDLIB_WHEEL_FILE) },
  server: {
    host: "0.0.0.0",
    port: 3009,
  },
  build: {
    outDir: "dist",
  },
});
