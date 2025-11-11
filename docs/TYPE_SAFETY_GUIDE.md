# Type Safety Guide

This guide explains how the repository enforces typing hygiene and how to fix
issues when the typing import checker flags problems.

## Quick Start

```bash
python tools/check_type_imports.py --apply
```

The command scans every Python file, finds missing imports from `typing`
(`typing_extensions` and `collections.abc` are handled too), and updates the
files automatically. Use `--check` instead of `--apply` to run a dry-run that
returns a non-zero exit code when problems are found.

## Workflow Integration

- **Pre-commit hook**: the repository ships with `githooks/pre-commit`. Configure
  Git to use it once per clone:

  ```bash
  git config core.hooksPath githooks
  ```

  The hook runs `python tools/check_type_imports.py --check` and blocks the
  commit when missing imports are detected.

- **Pre-commit framework**: `.pre-commit-config.yaml` defines the same check so
  that shared CI or local `pre-commit` installs stay in sync:

  ```bash
  pre-commit install
  ```

- **VS Code**: `.vscode/settings.json` enables Microsoft's type checker (basic
  mode) and routes MyPy diagnostics through the editor. Install the Python
  extension and reload the window to pick up the settings.

- **MyPy**: `mypy.ini` provides baseline configuration. Run manual checks with:

  ```bash
  python -m mypy .
  ```

## Troubleshooting

- **Hook fails during commit**: run `python tools/check_type_imports.py --apply`
  to accept the proposed fixes, then re-stage the modified files.
- **`pre-commit` fails in CI**: mirror the local fix above or pass
  `--show-diff-on-failure` to see the proposed changes.
- **VS Code highlights missing imports**: save the file after applying the
  script or run `Organize Imports` (`Shift+Alt+O`) to reformat.

## Maintenance Tips

- Update `TYPING_NAMES` inside `tools/check_type_imports.py` whenever new typing
  helpers are adopted project-wide.
- If a module uses `from __future__ import annotations` heavily, keep string
  annotations consistent -- the checker already parses string expressions but
  accurate imports help static analysis tools.
- For projects that should fail on unused typing imports, extend the script to
  inspect `analysis.unused` and surface warnings or auto-prune them.
