# Agent Guide for `cadbuildr-stdlib`

Standard library for cadbuildr with tools, parts, assemblies built on top of foundation

## Working in This Library

- Read [`SKILL.md`](SKILL.md) first for domain conventions, coordinate frames, mating interfaces, and usage recipes.
- **Package modules**: `cadbuildr/catalogs/`, `cadbuildr/drives/`, `cadbuildr/stdlib/`.
- **Shared interfaces & reuse**: Expose vendor-neutral base classes, anchor coordinate frames (`+Z` outward face normal), and typed `Interface` / `@mate_rule` contracts so `vendor-*` catalogs and downstream CAD projects can subclass or mate parts without duplicating geometry. Reuse fasteners, bearings, bolt circles, and catalog primitives from `cadbuildr-stdlib`.
- **Part registration**: Register public parts with `@part(...)` so the CADbuildr Hub catalog indexes categories, parameters, and examples.
- **Documentation & hygiene**: Describe what the library provides and how to use it in the present tense. Never write changelog, migration, or genealogy notes or internal platform tooling references into descriptions, READMEs, skills, or docstrings.
- **Verification**: Run `uv run pytest` (or `python -m unittest`) and verify example `show()` views build cleanly without geometric interference before pushing or tagging a release.

## Package rules

- Declare every item with `@part` / `@assembly`: typed inputs, category, catalog_id, docstring Args.
- Dimensions come from a standard's table keyed by designation; unknown keys raise naming choices.
- Every part has anchors (+Z = outward normal or axis) and an interface where a type exists.
- Place parts with joints, `assembly.connect` and connection helpers — never translate / tf=.
- New items need an anchor contract in tests/test_anchors.py; every option must build a DAG.
- Units are millimetres; rotational parts are built along +Z from z=0.
- Keep the public API backward-compatible: deprecate (DeprecationWarning), do not break.
