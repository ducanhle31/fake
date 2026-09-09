#!/usr/bin/env python3
"""
Script to detect modified Odoo modules using Git diff.
Outputs a comma-separated list of module names for Odoo CLI arguments (-i, -u).
"""

import os
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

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
    # Try git diff against PR base ref, target branch or previous commit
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
                check=True
            )
            files = res.stdout.strip().splitlines()
            if files:
                return files
        except Exception:
            continue
            
    # Fallback to status if diff fails
    try:
        res = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True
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

def get_changed_modules(root_dir):
    changed_files = get_changed_files()
    modules = set()

    for file_path in changed_files:
        # Get relative path parts
        parts = file_path.replace("\\", "/").split("/")
        if not parts:
            continue
        
        # Top-level directory candidate
        module_candidate = parts[0]
        if module_candidate in IGNORED_MODULES:
            continue

        manifest_path = os.path.join(root_dir, module_candidate, "__manifest__.py")
        if os.path.exists(manifest_path):
            modules.add(module_candidate)

    return sorted(list(modules))

if __name__ == "__main__":
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    modules = get_changed_modules(repo_root)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--github-output":
        module_str = ",".join(modules) if modules else "th_base"
        print(f"modules={module_str}")
        print(f"has_changes={'true' if modules else 'false'}")
    else:
        if modules:
            print(",".join(modules))
        else:
            print("th_base")
