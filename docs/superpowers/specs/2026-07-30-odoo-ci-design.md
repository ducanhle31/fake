# Design Spec: Odoo 16 GitHub Actions CI Pipeline

**Date:** 2026-07-30  
**Target Repository:** `sambala` (Odoo 16.0 Addons)  
**CI Platform:** GitHub Actions (`.github/workflows/ci.yml`)

---

## 1. Overview & Objectives

The goal is to establish an automated Continuous Integration (CI) pipeline running entirely on GitHub Actions runners. It verifies all custom Odoo 16 modules (~120 modules in this repository) on every `push` and `pull_request` to ensure zero broken code reaches production or staging environments.

Key capabilities:
1. **Linting & Manifest Integrity**: Validates Python syntax (`ruff`) and checks all `__manifest__.py` files for valid Python dict structure and required keys.
2. **Dynamic Changed-Module Detection**: Identifies which Odoo module directories were modified in the commit/PR so CI execution is fast and targeted.
3. **Odoo Native Install (`-i`) & Update (`-u`) Testing**: Spawns a PostgreSQL 15 service container in GitHub Actions, initializes Odoo 16, installs (`-i`) modified modules, updates (`-u`) modified modules, and runs automated unit tests (`--test-enable`).

---

## 2. Architecture & Components

```
.github/
├── workflows/
│   └── ci.yml                         # Main GitHub Actions workflow
├── scripts/
│   ├── check_manifests.py             # Validates syntax & keys of all __manifest__.py files
│   └── get_changed_modules.py         # Detects modified module directories via git diff
└── odoo.conf                          # Minimal Odoo config for CI execution
```

---

## 3. Workflow Jobs Detail

### Job 1: `lint-and-syntax`
* **Runner**: `ubuntu-latest`
* **Python**: 3.10
* **Steps**:
  1. Checkout code (`actions/checkout@v4`).
  2. Setup Python 3.10 (`actions/setup-python@v5`).
  3. Run `check_manifests.py` to iterate over all directories containing `__manifest__.py` and verify `ast.literal_eval` parsing.
  4. Install `ruff` and run `ruff check .` for Python syntax error detection.

### Job 2: `odoo-install-update-test`
* **Runner**: `ubuntu-latest`
* **Service Container**: `postgres:15` (User: `odoo`, Pass: `odoo`, DB: `postgres`, Port: 5432)
* **Python**: 3.10
* **Steps**:
  1. Checkout repository with full depth (`fetch-depth: 0`) for git diff calculation.
  2. Setup Python 3.10 environment.
  3. Install Odoo 16 core Python dependencies (`pip install ...` or Odoo 16 wheels / source setup).
  4. Execute `get_changed_modules.py` to output a comma-separated list of modified modules (e.g. `th_base,th_crm`). If no specific module changed, defaults to verifying core base modules.
  5. **Install Step (`-i`)**: Run Odoo CLI to install modified modules into `ci_test_db`:
     `odoo -c .github/odoo.conf -d ci_test_db -i <modules> --stop-after-init`
  6. **Update & Test Step (`-u`)**: Run Odoo CLI to update modified modules and execute unit tests:
     `odoo -c .github/odoo.conf -d ci_test_db -u <modules> --test-enable --stop-after-init`

---

## 4. Trigger Configuration
Triggers on:
- `push` to branches: `main`, `master`, `production`, `dev`, `feature/*`, `fix/*`
- `pull_request` targeting: `main`, `master`, `production`
