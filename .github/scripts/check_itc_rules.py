#!/usr/bin/env python3
"""
ITC CI Gate Level 1 — Kiểm tra tuân thủ Bộ luật Mã nguồn ITC (L3, L4, L5, L6, L7, L8)
và kiểm tra tĩnh Odoo (Python syntax, XML well-formedness, ir.model.access.csv, Enterprise depends).

Chạy cục bộ để kiểm thử:
    python .github/scripts/check_itc_rules.py --local
Chạy trên GitHub Actions PR:
    python .github/scripts/check_itc_rules.py
"""

import ast
import csv
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Danh sách module legacy dính Enterprise (đồng bộ với get_changed_modules.py)
LEGACY_ENTERPRISE_MODULES = {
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

# Các module đặc trưng của Odoo Enterprise (không được phụ thuộc ở module CE mới/sửa)
ENTERPRISE_DEPENDS = {
    "web_enterprise",
    "account_accountant",
    "documents",
    "helpdesk",
    "approvals",
    "hr_payroll",
    "hr_appraisal",
    "voip",
    "planning",
    "sign",
    "industry_fsm",
    "quality_control",
    "web_studio",
    "social",
    "marketing_automation",
    "knowledge",
}

TEMPLATE_SUFFIXES = (".example", ".sample", ".template", ".dist")
JUNK_EXTENSIONS = (".sql", ".dump", ".bak", ".pyc")
JUNK_DIRS = ("node_modules/", "/node_modules/", "filestore/", "/filestore/")

RE_BRANCH = re.compile(
    r"^(project/[A-Za-z0-9._-]+|(feature|bugfix|hotfix)/[a-z0-9][a-z0-9._-]*)$"
)
RE_BRANCH_VN = re.compile(r"_v\d+($|[^a-z0-9])", re.I)
RE_MODULE_TH = re.compile(r"^th_[a-z0-9_]+$")
# Hỗ trợ cả SemVer Odoo (16.0.1.0.0) và định dạng ngày (16.0.YYYYMMDD / 16.0.DDMMYYYY)
RE_ODOO_VERSION = re.compile(r"^\d+\.\d+\.(\d+\.\d+\.\d+|\d{8}(\.\d+)?)$")

CSV_EXPECTED_HEADER = [
    "id",
    "name",
    "model_id:id",
    "group_id:id",
    "perm_read",
    "perm_write",
    "perm_create",
    "perm_unlink",
]


def git_cmd(args, cwd):
    return subprocess.check_output(["git"] + args, cwd=cwd, text=True, stderr=subprocess.DEVNULL)


def get_tracked_files(cwd):
    return git_cmd(["ls-files"], cwd).splitlines()


def get_diff_files(cwd, base_ref, diff_filter=None):
    cmd = ["diff", "--name-only"]
    if diff_filter:
        cmd.append(f"--diff-filter={diff_filter}")
    cmd.append(f"origin/{base_ref}...HEAD")
    try:
        return git_cmd(cmd, cwd).splitlines()
    except subprocess.CalledProcessError:
        return []


def read_manifest_from_ref(cwd, ref, path):
    try:
        txt = git_cmd(["show", f"{ref}:{path}"], cwd)
        return ast.literal_eval(txt)
    except Exception:
        return None


def check_l8_forbidden_files(all_files):
    errors = []
    for p in all_files:
        pl = p.lower()
        bn = os.path.basename(pl)
        if bn.endswith(TEMPLATE_SUFFIXES):
            continue
        if bn == ".env" or bn.startswith(".env."):
            errors.append(f"[L8] File cấu hình nhạy cảm: {p}")
        elif bn.endswith(".conf") or bn == "wp-config.php":
            errors.append(f"[L8] File cấu hình cấm (hãy đổi thành *.conf.template): {p}")
        elif pl.startswith("secrets/") or "/secrets/" in pl:
            errors.append(f"[L8] Thư mục secrets/ bị cấm: {p}")
        elif bn.endswith((".pem", ".key", ".p12", ".pfx")) or bn.startswith(("id_rsa", "id_ed25519")):
            errors.append(f"[L8] Khóa riêng tư bị cấm: {p}")
    return errors


def check_l7_junk_files(files_to_check):
    errors = []
    for p in files_to_check:
        pl = p.lower()
        if any(d in pl for d in JUNK_DIRS) or pl.endswith(JUNK_EXTENSIONS):
            errors.append(f"[L7] File/thư mục rác không được commit vào Git: {p}")
    return errors


def check_l4_branch_name(head_ref):
    if not head_ref:
        return []
    errors = []
    if not RE_BRANCH.match(head_ref):
        errors.append(
            f"[L4] Tên nhánh PR '{head_ref}' sai quy tắc "
            "(bắt buộc: project/*, feature/*, bugfix/*, hotfix/*)."
        )
    if RE_BRANCH_VN.search(head_ref):
        errors.append(f"[L4] Tên nhánh '{head_ref}' không được chứa hậu tố _vN.")
    return errors


def check_l3_new_modules(added_files):
    errors = []
    for p in added_files:
        if os.path.basename(p) in ("__manifest__.py", "__openerp__.py"):
            if p.startswith(("vendor/", "odoo/vendor/", "shared/", "addons-others/")):
                continue
            mod = os.path.basename(os.path.dirname(p))
            if mod and not RE_MODULE_TH.match(mod):
                errors.append(f"[L3] Module mới '{mod}' ({p}) phải bắt đầu bằng tiền tố 'th_'.")
    return errors


def check_l5_and_depends(cwd, base_ref, all_files, changed_files):
    errors = []
    manifests = [
        p for p in all_files if os.path.basename(p) in ("__manifest__.py", "__openerp__.py")
    ]
    touched_manifests = set()
    for mp in manifests:
        if mp.startswith(("vendor/", "odoo/vendor/", "shared/", "addons-others/")):
            continue
        mod_dir = os.path.dirname(mp)
        prefix = mod_dir + "/" if mod_dir else ""
        if any(c.startswith(prefix) for c in changed_files):
            touched_manifests.add(mp)

    for mp in sorted(touched_manifests):
        mod_name = os.path.basename(os.path.dirname(mp))
        new_mf = read_manifest_from_ref(cwd, "HEAD", mp)
        if not isinstance(new_mf, dict):
            errors.append(f"[L5] Không đọc được manifest hợp lệ: {mp}")
            continue

        # L5: Bắt buộc có version hợp lệ và tăng version khi sửa module
        new_ver = str(new_mf.get("version") or "").strip()
        if not new_ver:
            errors.append(f"[L5] {mp}: thiếu trường 'version'.")
        elif not RE_ODOO_VERSION.match(new_ver):
            errors.append(f"[L5] {mp}: version '{new_ver}' sai định dạng (VD: 16.0.1.0.1 hoặc 16.0.YYYYMMDD).")
        else:
            old_mf = read_manifest_from_ref(cwd, f"origin/{base_ref}", mp)
            if isinstance(old_mf, dict):
                old_ver = str(old_mf.get("version") or "").strip()
                if old_ver and new_ver == old_ver:
                    errors.append(
                        f"[L5] {mp}: đã sửa mã module nhưng chưa tăng version (vẫn là '{old_ver}')."
                    )

        # Kiểm tra depends không dính Enterprise (trừ module legacy đã đánh dấu)
        if mod_name not in LEGACY_ENTERPRISE_MODULES:
            deps = set(new_mf.get("depends") or [])
            bad_ent = sorted(deps & ENTERPRISE_DEPENDS)
            if bad_ent:
                errors.append(
                    f"[Odoo] {mp}: phụ thuộc module Enterprise bị cấm trên CE: {', '.join(bad_ent)}."
                )

    return errors


def check_l6_shared(cwd, base_ref, all_files, changed_files):
    errors = []
    warnings = []
    if not any(p.startswith("shared/") for p in all_files):
        return errors, warnings

    if "shared/SHARED_VERSION" not in all_files:
        errors.append("[L6] Có thư mục shared/ nhưng thiếu tệp shared/SHARED_VERSION.")
        return errors, warnings

    is_to_main = base_ref == "main"
    changed_shared = [p for p in changed_files if p.startswith("shared/")]
    if changed_shared:
        changed_other = [p for p in changed_files if not p.startswith("shared/")]
        if "shared/SHARED_VERSION" not in changed_shared:
            msg = "[L6] Đã sửa tệp trong shared/ nhưng không cập nhật shared/SHARED_VERSION."
            (errors if is_to_main else warnings).append(msg)
        elif changed_other:
            msg = "[L6] Nâng nền shared/ phải tách thành PR riêng, không trộn với sửa addons/."
            (errors if is_to_main else warnings).append(msg)

    sv_path = os.path.join(cwd, "shared", "SHARED_VERSION")
    if os.path.isfile(sv_path):
        with open(sv_path, "r", encoding="utf-8") as f:
            if not f.read().strip():
                errors.append("[L6] shared/SHARED_VERSION đang rỗng.")
    return errors, warnings


def check_static_syntax(cwd, files_to_check):
    errors = []
    for p in files_to_check:
        full_path = os.path.join(cwd, p)
        if not os.path.isfile(full_path):
            continue
        pl = p.lower()
        if pl.endswith(".py"):
            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    ast.parse(f.read(), filename=p)
            except SyntaxError as e:
                errors.append(f"[Python] Lỗi cú pháp {p}:{e.lineno}: {e.msg}")
            except Exception as e:
                errors.append(f"[Python] Không đọc được {p}: {e}")
        elif pl.endswith(".xml"):
            try:
                ET.parse(full_path)
            except ET.ParseError as e:
                errors.append(f"[XML] Lỗi cú pháp XML {p}: {e}")
        elif os.path.basename(pl) == "ir.model.access.csv":
            try:
                with open(full_path, "r", encoding="utf-8", newline="") as f:
                    rows = list(csv.reader(f))
                if not rows:
                    errors.append(f"[CSV] Tệp phân quyền rỗng: {p}")
                    continue
                header = [c.strip() for c in rows[0]]
                if header != CSV_EXPECTED_HEADER:
                    errors.append(
                        f"[CSV] {p}: header sai chuẩn (cần {', '.join(CSV_EXPECTED_HEADER)})."
                    )
                for idx, row in enumerate(rows[1:], start=2):
                    if not row or all(not c.strip() for c in row):
                        continue
                    if len(row) != 8:
                        errors.append(f"[CSV] {p}:{idx}: phải có đủ 8 cột (hiện có {len(row)}).")
            except Exception as e:
                errors.append(f"[CSV] Lỗi đọc {p}: {e}")
    return errors


def main():
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    is_local = "--local" in sys.argv
    warn_only = os.environ.get("WARN_ONLY", "false").lower() == "true"

    base_ref = os.environ.get("GITHUB_BASE_REF", "")
    head_ref = os.environ.get("GITHUB_HEAD_REF", "")
    is_pr = bool(base_ref) and not is_local

    all_files = get_tracked_files(repo_root)
    changed_files = get_diff_files(repo_root, base_ref) if is_pr else []
    added_files = get_diff_files(repo_root, base_ref, diff_filter="A") if is_pr else []

    errors = []
    warnings = []

    # 1. L8: Quét file cấm trên toàn bộ repo (luôn chạy)
    errors.extend(check_l8_forbidden_files(all_files))

    # 2. L7: Chặn file rác (trên PR kiểm file thay đổi; chạy local kiểm toàn repo dưới dạng cảnh báo nếu có legacy)
    if is_pr:
        errors.extend(check_l7_junk_files(changed_files))
    else:
        junk_all = check_l7_junk_files(all_files)
        warnings.extend(junk_all)

    # 3. Các luật theo PR (L3, L4, L5, L6)
    if is_pr:
        errors.extend(check_l4_branch_name(head_ref))
        errors.extend(check_l3_new_modules(added_files))
        errors.extend(check_l5_and_depends(repo_root, base_ref, all_files, changed_files))
        l6_err, l6_warn = check_l6_shared(repo_root, base_ref, all_files, changed_files)
        errors.extend(l6_err)
        warnings.extend(l6_warn)
        # Kiểm tra cú pháp Python / XML / CSV quyền trên các tệp thay đổi
        errors.extend(check_static_syntax(repo_root, changed_files))
    else:
        # Chế độ local/push: kiểm nhanh CSV quyền trên toàn repo để nắm hiện trạng
        csv_files = [p for p in all_files if os.path.basename(p).lower() == "ir.model.access.csv"]
        csv_issues = check_static_syntax(repo_root, csv_files)
        warnings.extend(csv_issues)

    print("=" * 64)
    print(f"ITC CI Gate Mức 1 | Mode: {'PR (' + head_ref + ' -> ' + base_ref + ')' if is_pr else 'Repo/Local'}")
    print(f"Tracked files: {len(all_files)} | Changed files: {len(changed_files)}")
    print("=" * 64)

    if warnings:
        print(f"\n[CẢNH BÁO - {len(warnings)}]:")
        for w in warnings[:30]:
            print(f"  - {w}")
        if len(warnings) > 30:
            print(f"  ... và {len(warnings) - 30} cảnh báo khác.")

    if errors:
        print(f"\n[LỖI CHẶN GỘP - {len(errors)}]:")
        for e in errors:
            print(f"  - {e}")
        if warn_only:
            print("\n[WARN_ONLY=true] Đang ở tuần chạy cảnh báo -> tạm cho qua để Dev làm quen.")
            sys.exit(0)
        sys.exit(1)

    print("\n[ĐẠT] Toàn bộ tiêu chí ITC CI Gate Mức 1 đã hợp lệ!")


if __name__ == "__main__":
    main()

