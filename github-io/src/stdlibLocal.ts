declare const __STDLIB_WHEEL_FILE__: string;

/**
 * Wheel filename that `uv build` writes in the Python package root (parent of
 * `github-io/`). vite.config.ts sets it from the version in `../pyproject.toml`,
 * so it follows the package version without a hand edit.
 */
export const LOCAL_STDLIB_WHEEL_FILE = __STDLIB_WHEEL_FILE__;

/** URL path segment the wheel is served under (vite.config.ts uses the same folder in `public/`). */
export const LOCAL_STDLIB_URL_SEGMENT = "local-stdlib";
