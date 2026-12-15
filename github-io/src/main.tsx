import React from "react";
import ReactDOM from "react-dom/client";
import { AnimatePresence, motion } from "framer-motion";
import { Boxes, Github, ExternalLink, X } from "lucide-react";

import { type KernelDag } from "@cadbuildr/cad-kernel-r3f";
import { type PyodideLike } from "@cadbuildr/cad-pyodide-runtime";
import {
  CadbuildrProvider,
  CadbuildrViewer,
  type SerializedMeshPayload,
} from "@cadbuildr/sdk-react";

import { BuiltViewer } from "./BuiltViewer";
import { resolveKernelApiBaseUrl } from "./kernelApiEnv";
import {
  KEYLESS_TOKEN,
  ON_CADBUILDR_SITE,
  builtFileUrl,
  keylessFetch,
  loadBuiltManifest,
  loadBuiltMesh,
  siteUrl,
  type BuiltEntry,
  type BuiltManifest,
} from "./site";
import {
  bootstrapRuntime,
  fetchManifest,
  renderPart,
  defaultConfig,
  type CatalogEntry,
  type ParamSpec,
  type PartConfig,
} from "./catalog";
import "./styles.css";

const SCENE_BG = "#0e1216";
const REPO_HTTPS = "https://github.com/cadbuildr/stdlib";
const CATEGORY_ORDER = [
  "Fasteners",
  "Linear Motion",
  "Bearings",
  "Power Transmission",
  "Actuators",
  "Profiles",
  "Motion Kits",
  "Gearbox",
];

// ---- render gate ----
// Must be 1: foundation's show() capture is a single global hook in the shared
// Pyodide instance, so overlapping renders would cross each other's DAGs (a part
// showing another part's mesh). Serialize end-to-end; lazy-loading keeps it snappy.
const MAX_CONCURRENT = 1;
let activeRenders = 0;
const renderQueue: Array<() => void> = [];
function scheduleRender<T>(task: () => Promise<T>): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const run = () => {
      activeRenders += 1;
      task()
        .then(resolve, reject)
        .finally(() => {
          activeRenders -= 1;
          const next = renderQueue.shift();
          if (next) next();
        });
    };
    if (activeRenders < MAX_CONCURRENT) run();
    else renderQueue.push(run);
  });
}

/** URL of the part's thumbnail, written by the site build (scripts/site_files.py). */
function thumbUrl(id: string): string {
  return siteUrl(`thumbnails/${id}.png`);
}

// ---- the 3D thumbnail / viewer for a single configured part ----
function PartViewer({
  pyodide,
  entry,
  config,
  camera,
}: {
  pyodide: PyodideLike;
  entry: CatalogEntry;
  config: PartConfig;
  camera: [number, number, number];
}): React.ReactElement {
  const [dag, setDag] = React.useState<KernelDag | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const key = JSON.stringify(config);

  React.useEffect(() => {
    let cancelled = false;
    setError(null);
    setDag(null);
    scheduleRender(() => renderPart(pyodide, entry, config))
      .then((d) => {
        if (!cancelled) setDag(d);
      })
      .catch((e) => {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e));
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  if (error) return <div className="viewer-status error mini">{error}</div>;
  if (!dag)
    return (
      <div className="viewer-status mini">
        <span className="spinner" />
      </div>
    );
  return (
    <CadbuildrViewer
      dag={dag}
      background={SCENE_BG}
      cameraPosition={camera}
      autoFit
      meshPosition={[0, 0, 0]}
      showHelpers={false}
      onError={(e) => setError(e.message)}
    />
  );
}

// ---- card in the grid ----
function PartCard({
  entry,
  onOpen,
}: {
  entry: CatalogEntry;
  onOpen: (e: CatalogEntry) => void;
}): React.ReactElement {
  // A copy of the site without built files has no thumbnails: show a
  // placeholder instead of a broken image.
  const [thumbMissing, setThumbMissing] = React.useState(false);
  return (
    <motion.button
      className={`card${entry.featured ? " featured" : ""}`}
      onClick={() => onOpen(entry)}
      initial={{ opacity: 0, y: 12 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-40px" }}
      whileHover={{ y: -4 }}
      transition={{ duration: 0.3 }}
    >
      <div className="card-canvas">
        {thumbMissing ? (
          <div className="thumb thumb-missing">
            <Boxes size={36} />
            <span>open to render</span>
          </div>
        ) : (
          <img
            className="thumb"
            src={thumbUrl(entry.id)}
            alt={entry.name}
            loading="lazy"
            onError={() => setThumbMissing(true)}
          />
        )}
      </div>
      <div className="card-body">
        <h3>{entry.name}</h3>
        <span className="standard">{entry.standard}</span>
        <p>{entry.description}</p>
      </div>
    </motion.button>
  );
}

// ---- configurator drawer ----
function controlValue(spec: ParamSpec, raw: string): string | number | boolean {
  if (spec.kind === "number") return Number(raw);
  if (spec.kind === "bool") return raw === "true";
  return raw;
}

/** A configuration value as Python source: "M8", True, 12.5. */
function pythonLiteral(value: string | number | boolean): string {
  if (typeof value === "string") return JSON.stringify(value);
  if (typeof value === "boolean") return value ? "True" : "False";
  return String(value);
}

function Configurator({
  pyodide,
  entry,
  built,
  onNeedRuntime,
  onClose,
}: {
  pyodide: PyodideLike | null;
  entry: CatalogEntry;
  /** The part as built with the site, at its default configuration; null when it was not built. */
  built: BuiltEntry | null;
  /** Called when the part has to be built in the browser. */
  onNeedRuntime: () => void;
  onClose: () => void;
}): React.ReactElement {
  const initial = React.useMemo(() => defaultConfig(entry), [entry]);
  const [config, setConfig] = React.useState<PartConfig>(initial);
  const set = (name: string, value: string | number | boolean) =>
    setConfig((c) => ({ ...c, [name]: value }));

  // The built mesh is the default configuration. Any other one, or a part
  // without a built mesh, is built in the browser.
  const [builtMesh, setBuiltMesh] = React.useState<SerializedMeshPayload | null>(null);
  const [builtFailed, setBuiltFailed] = React.useState(false);
  const isDefault = JSON.stringify(config) === JSON.stringify(initial);
  const live = !built || builtFailed || !isDefault;

  React.useEffect(() => {
    if (!built) return;
    let cancelled = false;
    loadBuiltMesh(built)
      .then((mesh) => {
        if (!cancelled) setBuiltMesh(mesh);
      })
      .catch(() => {
        if (!cancelled) setBuiltFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [built]);

  React.useEffect(() => {
    if (live) onNeedRuntime();
  }, [live, onNeedRuntime]);

  return (
    <motion.aside
      className="drawer"
      initial={{ x: "100%" }}
      animate={{ x: 0 }}
      exit={{ x: "100%" }}
      transition={{ type: "spring", stiffness: 320, damping: 36 }}
    >
      <div className="drawer-head">
        <div>
          <h2>{entry.name}</h2>
          <span className="standard">{entry.standard}</span>
        </div>
        <button className="icon-btn" onClick={onClose} aria-label="Close">
          <X size={18} />
        </button>
      </div>

      <div className="drawer-canvas">
        {!live && built ? (
          builtMesh ? (
            <div className="built-stage">
              <BuiltViewer
                modelKey={entry.id}
                meshPayload={builtMesh}
                background={SCENE_BG}
                cameraPosition={[160, 120, 200]}
                fov={45}
                meshPosition={[0, 0, 0]}
                // The built mesh is Z up, like kernel-api's: stand it up for the Y-up scene.
                meshRotation={[-Math.PI / 2, 0, 0]}
              />
              <nav className="built-downloads" aria-label="Download this part">
                {built.artifacts.step ? (
                  <a href={builtFileUrl(built.artifacts.step)} download>
                    STEP
                  </a>
                ) : null}
                {built.artifacts.glb ? (
                  <a href={builtFileUrl(built.artifacts.glb)} download>
                    GLB
                  </a>
                ) : null}
              </nav>
            </div>
          ) : (
            <div className="viewer-status">
              <span className="spinner" />
            </div>
          )
        ) : pyodide ? (
          <PartViewer pyodide={pyodide} entry={entry} config={config} camera={[160, 120, 200]} />
        ) : (
          <div className="viewer-status">
            <span className="spinner" /> Booting in-browser CAD…
          </div>
        )}
      </div>

      <div className="drawer-body">
        <p className="muted">{entry.description}</p>
        <div className="controls">
          {entry.params.map((spec) => (
            <label key={spec.name} className="control">
              <span className="control-label">
                {spec.label ?? spec.name}
                {spec.unit ? <em> ({spec.unit})</em> : null}
              </span>
              {spec.kind === "enum" ? (
                <select
                  value={String(config[spec.name])}
                  onChange={(e) => set(spec.name, controlValue(spec, e.target.value))}
                >
                  {(spec.choices ?? []).map((c) => (
                    <option key={String(c)} value={String(c)}>
                      {String(c)}
                    </option>
                  ))}
                </select>
              ) : spec.kind === "bool" ? (
                <select
                  value={String(config[spec.name])}
                  onChange={(e) => set(spec.name, controlValue(spec, e.target.value))}
                >
                  <option value="true">on</option>
                  <option value="false">off</option>
                </select>
              ) : (
                <span className="range">
                  <input
                    type="range"
                    min={spec.min}
                    max={spec.max}
                    step={spec.step ?? 1}
                    value={Number(config[spec.name])}
                    onChange={(e) => set(spec.name, controlValue(spec, e.target.value))}
                  />
                  <output>{String(config[spec.name])}</output>
                </span>
              )}
            </label>
          ))}
        </div>

        <div className="snippet">
          <span className="snippet-label">Python</span>
          <code>
            from cadbuildr.foundation import show
            <br />
            from {entry.module} import {entry.cls}
            <br />
            show({entry.cls}({Object.entries(config)
              .map(([k, v]) => `${k}=${pythonLiteral(v)}`)
              .join(", ")}))
          </code>
        </div>
      </div>
    </motion.aside>
  );
}

function App(): React.ReactElement {
  const [pyodide, setPyodide] = React.useState<PyodideLike | null>(null);
  const [entries, setEntries] = React.useState<CatalogEntry[] | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [open, setOpen] = React.useState<CatalogEntry | null>(null);
  // The parts built with the site: undefined until the page knows, null when
  // this copy of the site has none.
  const [built, setBuilt] = React.useState<BuiltManifest | null | undefined>(undefined);
  // Python is only downloaded once a part has to be built in the browser.
  const [runtimeWanted, setRuntimeWanted] = React.useState(false);
  const needRuntime = React.useCallback(() => setRuntimeWanted(true), []);

  const kernelApiBaseUrl = React.useMemo(() => resolveKernelApiBaseUrl(), []);
  const sdkKeyId = React.useMemo(
    () => (import.meta.env.VITE_CADBUILDR_SDK_KEY_ID as string | undefined)?.trim() || undefined,
    [],
  );
  const hubBaseUrl = React.useMemo(
    () => (import.meta.env.VITE_CADBUILDR_HUB_BASE_URL as string | undefined)?.trim() || undefined,
    [],
  );
  const projectKey = React.useMemo(
    () => (import.meta.env.VITE_CADBUILDR_PROJECT_KEY as string | undefined)?.trim() || "stdlib",
    [],
  );
  // Optional pre-minted server-flow token (skips the hub mint). Useful for
  // self-hosted kernel-api or local verification.
  const sessionToken = React.useMemo(
    () => (import.meta.env.VITE_CADBUILDR_SESSION_TOKEN as string | undefined)?.trim() || undefined,
    [],
  );

  React.useEffect(() => {
    let cancelled = false;
    // The catalogue and the built parts are files of the site: the grid and a
    // part at its default configuration need nothing else.
    fetch(siteUrl("catalog.json"))
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null)
      .then((j) => {
        if (cancelled) return;
        if (j) setEntries((cur) => cur ?? j);
        // Without the file, the catalogue is read from the installed package.
        else setRuntimeWanted(true);
      });
    void loadBuiltManifest().then((manifest) => {
      if (!cancelled) setBuilt(manifest);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  React.useEffect(() => {
    if (!runtimeWanted) return;
    let cancelled = false;
    (async () => {
      try {
        const py = await bootstrapRuntime();
        if (cancelled) return;
        setPyodide(py);
        const manifest = await fetchManifest(py);
        if (cancelled) return;
        setEntries(manifest);
      } catch (e) {
        if (!cancelled && !entries) setError(e instanceof Error ? e.message : String(e));
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runtimeWanted]);

  const byCategory = React.useMemo(() => {
    const map = new Map<string, CatalogEntry[]>();
    for (const e of entries ?? []) {
      if (!map.has(e.category)) map.set(e.category, []);
      map.get(e.category)!.push(e);
    }
    const ordered = [...map.keys()].sort(
      (a, b) => (CATEGORY_ORDER.indexOf(a) + 1 || 99) - (CATEGORY_ORDER.indexOf(b) + 1 || 99),
    );
    return ordered.map((cat) => [cat, map.get(cat)!] as const);
  }, [entries]);

  const partCount = entries?.length ?? 0;

  const content = (
    <div className="page">
      <header className="topbar">
        <span className="brand">
          <Boxes size={18} className="brand-icon" /> CADbuildr <span className="sep">/</span> stdlib
        </span>
        <span className="links">
          <a href="https://cadbuildr.com" target="_blank" rel="noreferrer">
            cadbuildr.com <ExternalLink size={12} style={{ verticalAlign: "-1px" }} />
          </a>
          <a href={REPO_HTTPS} target="_blank" rel="noreferrer">
            <Github size={14} style={{ verticalAlign: "-2px", marginRight: 4 }} />
            Source
          </a>
        </span>
      </header>

      <section className="hero">
        <h1>
          The standard library, <span className="emph">part by part.</span>
        </h1>
        <p className="lead">
          Every part below is parametric Python built on <code>cadbuildr-foundation</code>.
          Browse by category, open a part, download it as STEP, or dial in its size and
          rebuild it in your browser — the exact <code>import</code> + call is shown for
          you to paste.
        </p>
        <div className="badges">
          <span className="badge">{partCount} parts</span>
          <span className="badge gray">DIN / ISO grounded</span>
          <span className="badge gray">Pyodide → kernel-api → R3F</span>
        </div>
      </section>

      {error ? (
        <div className="viewer-status error big">{error}</div>
      ) : !entries ? (
        <div className="viewer-status big">
          <span className="spinner" />
          Loading the catalogue…
        </div>
      ) : (
        byCategory.map(([cat, items]) => (
          <section className="cat" key={cat}>
            <div className="cat-head">
              <h2>{cat}</h2>
              <span className="cat-count">{items.length}</span>
            </div>
            <div className="grid">
              {items.map((e) => (
                <PartCard key={e.id} entry={e} onOpen={setOpen} />
              ))}
            </div>
          </section>
        ))
      )}

      <footer className="foot">
        <a className="powered-by" href="https://cadbuildr.com" target="_blank" rel="noreferrer">
          <span>Powered by</span>
          <img src="cadbuildr-logo.svg" alt="CADbuildr" />
          <span className="cb">CADbuildr</span>
        </a>
        <span>MIT — fork freely.</span>
      </footer>

      <AnimatePresence>
        {open ? (
          <>
            <motion.div
              className="scrim"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setOpen(null)}
            />
            {built === undefined ? null : (
              <Configurator
                key={open.id}
                pyodide={pyodide}
                entry={open}
                built={built?.entries.find((b) => b.id === open.id) ?? null}
                onNeedRuntime={needRuntime}
                onClose={() => setOpen(null)}
              />
            )}
          </>
        ) : null}
      </AnimatePresence>
    </div>
  );

  if (!sdkKeyId && !sessionToken && !ON_CADBUILDR_SITE) {
    return (
      <div className="page">
        <div className="viewer-status error big" style={{ flexDirection: "column", gap: 8 }}>
          <strong>No SDK key configured.</strong>
          <span style={{ maxWidth: 420, textAlign: "center" }}>
            Set <code>VITE_CADBUILDR_SDK_KEY_ID</code> (or the GitHub Actions secret{" "}
            <code>CADBUILDR_SDK_KEY_ID</code>). Get a key from{" "}
            <a href="https://hub.cadbuildr.com/settings" target="_blank" rel="noreferrer">
              hub Settings
            </a>
            .
          </span>
        </div>
      </div>
    );
  }

  // Server flow (sessionToken) takes precedence and skips the hub mint; otherwise
  // use the publishable keyId browser flow.
  const providerAuth = sessionToken
    ? { sessionToken }
    : ON_CADBUILDR_SITE
      ? { sessionToken: KEYLESS_TOKEN, fetchImpl: keylessFetch }
      : { keyId: sdkKeyId, projectKey };

  return (
    <CadbuildrProvider baseUrl={kernelApiBaseUrl} hubBaseUrl={hubBaseUrl} {...providerAuth}>
      {content}
    </CadbuildrProvider>
  );
}

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(<App />);
