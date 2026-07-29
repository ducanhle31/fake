#!/usr/bin/env python3
"""
Script to validate all Odoo __manifest__.py files in the repository.
Checks:
1. Python syntax validity (using ast.literal_eval).
2. Manifest structure is a valid dictionary.
3. Presence of mandatory key ('name').
4. Warnings for missing recommended keys ('version', 'depends').
"""

import ast
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REQUIRED_KEYS = ["name"]
RECOMMENDED_KEYS = ["version", "depends"]

def check_manifests(root_dir):
    errors = []
    warnings = []
    checked_count = 0

    for dirpath, dirnames, filenames in os.walk(root_dir):
        rel_dir = os.path.relpath(dirpath, root_dir)
        if rel_dir.startswith(".") or "/." in rel_dir or "\\." in rel_dir:
            continue
        
        if "__manifest__.py" in filenames:
            checked_count += 1
            manifest_path = os.path.join(dirpath, "__manifest__.py")
            rel_path = os.path.relpath(manifest_path, root_dir)

            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # Parse python AST safely
                manifest_dict = ast.literal_eval(content)

                if not isinstance(manifest_dict, dict):
                    errors.append(f"[{rel_path}] Manifest content is not a dictionary.")
                    continue

                missing_req = [key for key in REQUIRED_KEYS if key not in manifest_dict]
                if missing_req:
                    errors.append(f"[{rel_path}] Missing required keys: {', '.join(missing_req)}")

                missing_rec = [key for key in RECOMMENDED_KEYS if key not in manifest_dict]
                if missing_rec:
                    warnings.append(f"[{rel_path}] Missing recommended keys: {', '.join(missing_rec)}")

            except Exception as e:
                errors.append(f"[{rel_path}] Syntax/Parsing error: {e}")

    print(f"Checked {checked_count} Odoo __manifest__.py files.")

    if warnings:
        print(f"\nMANIFEST WARNINGS ({len(warnings)}):")
        for warn in warnings:
            print(f"  [WARN] {warn}")

    if errors:
        print(f"\nMANIFEST ERRORS ({len(errors)}):")
        for err in errors:
            print(f"  [ERROR] {err}")
        return False
    else:
        print("\n[SUCCESS] All Odoo manifests passed required syntax & structure checks!")
        return True

if __name__ == "__main__":
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    success = check_manifests(repo_root)
    if not success:
        sys.exit(1)
