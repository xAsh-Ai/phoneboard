# Contributing Guide

Thanks for helping improve PhoneBoard! Follow the steps below to keep the code
base healthy and type safe.

## Environment Setup

1. Use Python 3.11 or newer.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Install the local hooks once per clone:

   ```bash
   git config core.hooksPath githooks
   pre-commit install
   ```

## Before You Commit

1. Format and lint as needed (Black, Ruff, etc. when applicable).
2. Run the typing import checker. It fixes issues automatically when
   `--apply` is passed:

   ```bash
   python tools/check_type_imports.py --apply
   ```

3. Run MyPy for deeper validation:

   ```bash
   python -m mypy .
   ```

4. Add relevant tests (unit, integration, GUI smoke) when functionality
   changes.

The pre-commit hook and the `pre-commit` framework both run the typing import
checker in `--check` mode, so commits will fail if missing imports remain.

## Pull Request Checklist

- [ ] Explain the user-facing change in the description.
- [ ] Reference issues / tickets if they exist.
- [ ] Include screenshots for GUI changes.
- [ ] Update documentation when behavior or tooling changes.
