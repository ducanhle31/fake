#!/usr/bin/env python3
"""
Script to detect modified Odoo modules and their reverse dependencies (Affected Graph).
Supports ITC multi-folder addons layout: addons-th/ and addons-others/ (and fallback root).
Outputs:
- Comma-separated list of affected modules for install/update checks (-i, -u).
- JSON test matrix for GitHub Actions dynamic strategy.
"""

import ast
import json
import os
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Thư mục chứa module Odoo trong repo
ADDONS_ROOTS = ("addons-th", "addons-others")

# Modules that are deprecated or depend on Odoo Enterprise (should not be installed in CE CI)
IGNORED_MODULES = {
    "th_appraisals",
    "th_approvals",
    "th_documents",
    "th_documents_hr",
    "th_documents_project_itc",
    "th_helpdesk",
    "th_hide_spreadsheet_export",
    "th_payroll",
    "th_payroll_account",
    "th_voip",
}


def get_changed_files():
    target_refs = []
    base_ref = os.environ.get("GITHUB_BASE_REF")
    if base_ref:
        target_refs.extend([f"origin/{base_ref}", base_ref])
    target_refs.extend(["origin/main", "origin/master", "origin/dev", "HEAD~1"])

    for ref in target_refs:
        try:
            res = subprocess.run(
                ["git", "diff", "--name-only", ref],
                capture_output=True,
                text=True,
                check=True,
            )
            files = res.stdout.strip().splitlines()
            if files:
                return files
        except Exception:
            continue

    try:
        res = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
        )
        files = []
        for line in res.stdout.strip().splitlines():
            if line:
                parts = line.strip().split()
                if len(parts) >= 2:
                    files.append(parts[-1])
        return files
    except Exception:
        return []


def iter_addon_dirs(root_dir):
    """Yield (module_name, module_abs_path) across ADDONS_ROOTS (and fallback root)."""
    found = False
    for sub in ADDONS_ROOTS:
        sub_path = os.path.join(root_dir, sub)
        if not os.path.isdir(sub_path):
            continue
        found = True
        for item in os.listdir(sub_path):
            if item in IGNORED_MODULES or item.startswith("."):
                continue
            mod_path = os.path.join(sub_path, item)
            if os.path.isfile(os.path.join(mod_path, "__manifest__.py")):
                yield item, mod_path

    if not found:
        for item in os.listdir(root_dir):
            if item in IGNORED_MODULES or item.startswith("."):
                continue
            mod_path = os.path.join(root_dir, item)
            if os.path.isfile(os.path.join(mod_path, "__manifest__.py")):
                yield item, mod_path


def build_dependency_graph(root_dir):
    """
    Scans all manifests in ADDONS_ROOTS and builds:
    - reverse_deps: dict {dep_module -> set(dependent_modules)}
    - modules_with_tests: set of modules that have a tests/ directory
    - all_local_modules: set of all local module names
    """
    reverse_deps = {}
    modules_with_tests = set()
    all_local_modules = set()

    for mod_name, mod_path in iter_addon_dirs(root_dir):
        all_local_modules.add(mod_name)
        manifest_path = os.path.join(mod_path, "__manifest__.py")
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                data = ast.literal_eval(f.read())
                for d in data.get("depends", []):
                    reverse_deps.setdefault(d, set()).add(mod_name)
        except Exception:
            pass

        if os.path.isdir(os.path.join(mod_path, "tests")):
            modules_with_tests.add(mod_name)

    return reverse_deps, modules_with_tests, all_local_modules


def extract_module_from_path(file_path, all_local):
    parts = file_path.replace("\\", "/").split("/")
    if not parts:
        return None
    # Cấu trúc addons-th/<module>/... hoặc addons-others/<module>/...
    if len(parts) >= 2 and parts[0] in ADDONS_ROOTS:
        cand = parts[1]
        if cand in all_local and cand not in IGNORED_MODULES:
            return cand
    # Fallback nếu module ở root
    if parts[0] in all_local and parts[0] not in IGNORED_MODULES:
        return parts[0]
    return None


def get_affected_modules(root_dir, direct_modules=None):
    reverse_deps, modules_with_tests, all_local = build_dependency_graph(root_dir)

    if direct_modules is None:
        changed_files = get_changed_files()
        direct_modules = set()
        for file_path in changed_files:
            mod = extract_module_from_path(file_path, all_local)
            if mod:
                direct_modules.add(mod)

    # Compute transitive affected modules via BFS
    affected = set(direct_modules)
    queue = list(direct_modules)
    while queue:
        curr = queue.pop(0)
        for dep in reverse_deps.get(curr, []):
            if dep not in affected and dep not in IGNORED_MODULES:
                affected.add(dep)
                queue.append(dep)

    test_modules = sorted([m for m in affected if m in modules_with_tests])
    return sorted(list(affected)), test_modules


if __name__ == "__main__":
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

    manual_input = os.environ.get("MANUAL_MODULES", "").strip()
    if manual_input:
        direct = set([m.strip() for m in manual_input.split(",") if m.strip()])
    else:
        direct = None

    affected_mods, test_mods = get_affected_modules(repo_root, direct)

    module_str = ",".join(affected_mods) if affected_mods else "th_base"
    has_tests = "true" if len(test_mods) > 0 else "false"
    matrix_json = json.dumps({"include": [{"module": m} for m in test_mods]}) if test_mods else "{}"

    if len(sys.argv) > 1 and sys.argv[1] == "--github-output":
        output_file = os.environ.get("GITHUB_OUTPUT")
        if output_file:
            with open(output_file, "a", encoding="utf-8") as f:
                f.write(f"modules={module_str}\n")
                f.write(f"has_tests={has_tests}\n")
                f.write(f"test_matrix={matrix_json}\n")
        print(f"modules={module_str}")
        print(f"has_tests={has_tests}")
        print(f"test_matrix={matrix_json}")
    else:
        print(f"Affected modules ({len(affected_mods)}): {module_str}")
        print(f"Testable modules ({len(test_mods)}): {','.join(test_mods) if test_mods else 'None'}")
