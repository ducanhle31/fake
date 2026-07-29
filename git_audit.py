# import subprocess
# from openpyxl import Workbook


# MASTER = "origin/master"
# PRODUCTION = "origin/production"


# def run_git(cmd):
#     result = subprocess.run(
#         cmd,
#         shell=True,
#         capture_output=True,
#         text=True,
#         encoding="utf-8",
#         errors="ignore",
#     )

#     return result.stdout.strip()


# #############################################
# # Lấy danh sách file khác nhau
# #############################################

# def get_changed_files():

#     cmd = f'git diff --name-status {PRODUCTION} {MASTER}'

#     output = run_git(cmd)

#     files = []

#     for line in output.splitlines():

#         if not line.strip():
#             continue

#         parts = line.split("\t")

#         if len(parts) < 2:
#             continue

#         status = parts[0]
#         path = parts[-1]

#         module = ""

#         if "addons/" in path:
#             arr = path.split("/")
#             idx = arr.index("addons")

#             if idx + 1 < len(arr):
#                 module = arr[idx + 1]

#         relative = path

#         if module:
#             relative = "/".join(arr[idx + 2 :])

#         files.append(
#             {
#                 "status": status,
#                 "module": module,
#                 "path": path,
#                 "file": relative,
#             }
#         )

#     return files


# #############################################
# # Lấy commit theo file
# #############################################

# def get_commits(branch_range, file_path):

#     cmd = (
#         f'git log {branch_range} '
#         f'--pretty=format:"%H|%h|%an|%ad|%s" '
#         f'--date=short '
#         f'-- "{file_path}"'
#     )

#     output = run_git(cmd)

#     commits = []

#     for line in output.splitlines():

#         if not line.strip():
#             continue

#         cols = line.split("|", 4)

#         if len(cols) != 5:
#             continue

#         commits.append(
#             {
#                 "hash": cols[0],
#                 "short": cols[1],
#                 "author": cols[2],
#                 "date": cols[3],
#                 "message": cols[4],
#             }
#         )

#     return commits


# #############################################
# # Main
# #############################################

# files = get_changed_files()

# wb = Workbook()

# ws = wb.active

# ws.title = "Audit"

# ws.append(
#     [
#         "Module",
#         "File",
#         "Status",
#         "Master Count",
#         "PRD Count",
#         "Last Master",
#         "Last PRD",
#         "Master Commits",
#         "PRD Commits",
#         "Decision",
#     ]
# )

# for item in files:

#     master_commits = get_commits(
#         f"{PRODUCTION}..{MASTER}",
#         item["path"],
#     )

#     prd_commits = get_commits(
#         f"{MASTER}..{PRODUCTION}",
#         item["path"],
#     )

#     last_master = ""

#     if master_commits:
#         c = master_commits[0]
#         last_master = f'{c["short"]} {c["message"]}'

#     last_prd = ""

#     if prd_commits:
#         c = prd_commits[0]
#         last_prd = f'{c["short"]} {c["message"]}'

#     master_text = "\n".join(
#         [
#             f'{c["short"]} | {c["author"]} | {c["date"]} | {c["message"]}'
#             for c in master_commits
#         ]
#     )

#     prd_text = "\n".join(
#         [
#             f'{c["short"]} | {c["author"]} | {c["date"]} | {c["message"]}'
#             for c in prd_commits
#         ]
#     )

#     ws.append(
#         [
#             item["module"],
#             item["file"],
#             item["status"],
#             len(master_commits),
#             len(prd_commits),
#             last_master,
#             last_prd,
#             master_text,
#             prd_text,
#             "",
#         ]
#     )

# wb.save("git_branch_audit.xlsx")

# print("Done.")

import re
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from openpyxl import Workbook


MASTER = "origin/master"
PRODUCTION = "origin/production"
MAX_WORKERS = 12  # tăng/giảm tùy CPU & tốc độ ổ đĩa; git là I/O-bound nên có thể set cao hơn số core


def run_git(cmd):
    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    return result.stdout


#############################################
# Lấy danh sách file khác nhau
#############################################

def get_changed_files():
    cmd = f'git diff --name-status {PRODUCTION} {MASTER}'
    output = run_git(cmd).strip()

    files = []
    for line in output.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            continue

        status = parts[0]
        path = parts[-1]

        module = ""
        arr = path.split("/")
        if "addons" in arr:
            idx = arr.index("addons")
            if idx + 1 < len(arr):
                module = arr[idx + 1]

        relative = path
        if module:
            relative = "/".join(arr[idx + 2:])

        files.append({
            "status": status,
            "module": module,
            "path": path,
            "file": relative,
        })
    return files


#############################################
# Lấy commit theo file (giữ nguyên bản gốc)
#############################################

def get_commits(branch_range, file_path):
    cmd = (
        f'git log {branch_range} '
        f'--pretty=format:"%H|%h|%an|%ad|%s" '
        f'--date=short '
        f'-- "{file_path}"'
    )
    output = run_git(cmd).strip()

    commits = []
    for line in output.splitlines():
        if not line.strip():
            continue
        cols = line.split("|", 4)
        if len(cols) != 5:
            continue
        commits.append({
            "hash": cols[0], "short": cols[1],
            "author": cols[2], "date": cols[3], "message": cols[4],
        })
    return commits


#############################################
# Diff nguyên văn của file
#############################################

def get_diff_content(file_path):
    cmd = f'git diff {MASTER} {PRODUCTION} -- "{file_path}"'
    return run_git(cmd)


#############################################
# Blame theo từng hunk thay đổi
#############################################

HUNK_RE = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')


def parse_unified0_hunks(diff_text):
    hunks = []
    for line in diff_text.splitlines():
        m = HUNK_RE.match(line)
        if not m:
            continue
        old_start = int(m.group(1))
        old_count = int(m.group(2)) if m.group(2) is not None else 1
        new_start = int(m.group(3))
        new_count = int(m.group(4)) if m.group(4) is not None else 1
        hunks.append({
            "old_start": old_start, "old_count": old_count,
            "new_start": new_start, "new_count": new_count,
        })
    return hunks


def blame_range(branch, file_path, start, end):
    if start is None or end is None or end < start:
        return []

    cmd = (
        f'git blame -L {start},{end} --line-porcelain '
        f'{branch} -- "{file_path}"'
    )
    output = run_git(cmd)

    results = []
    current = {}
    for line in output.splitlines():
        if re.match(r'^[0-9a-f]{40} ', line):
            if current:
                results.append(current)
            parts = line.split()
            current = {"hash": parts[0], "short": parts[0][:8]}
        elif line.startswith("author "):
            current["author"] = line[len("author "):]
        elif line.startswith("author-time "):
            current["author_time"] = line[len("author-time "):]
        elif line.startswith("summary "):
            current["summary"] = line[len("summary "):]
    if current:
        results.append(current)
    return results


def get_line_level_blame(file_path):
    diff0 = run_git(f'git diff --unified=0 {MASTER} {PRODUCTION} -- "{file_path}"')
    hunks = parse_unified0_hunks(diff0)
    if not hunks:
        return ""

    blocks = []
    for h in hunks:
        blocks.append(f"@@ -{h['old_start']},{h['old_count']} +{h['new_start']},{h['new_count']} @@")

        if h["old_count"] > 0:
            old_end = h["old_start"] + h["old_count"] - 1
            master_blame = blame_range(MASTER, file_path, h["old_start"], old_end)
            seen = set()
            for c in master_blame:
                if c["hash"] in seen:
                    continue
                seen.add(c["hash"])
                blocks.append(
                    f'  [Master][-] {c["short"]} | {c.get("author","")} | '
                    f'{c.get("summary","")}'
                )
        else:
            blocks.append("  [Master][-] (không có dòng bị xóa)")

        if h["new_count"] > 0:
            new_end = h["new_start"] + h["new_count"] - 1
            prd_blame = blame_range(PRODUCTION, file_path, h["new_start"], new_end)
            seen = set()
            for c in prd_blame:
                if c["hash"] in seen:
                    continue
                seen.add(c["hash"])
                blocks.append(
                    f'  [PRD][+] {c["short"]} | {c.get("author","")} | '
                    f'{c.get("summary","")}'
                )
        else:
            blocks.append("  [PRD][+] (không có dòng được thêm)")

    return "\n".join(blocks)


#############################################
# Xử lý 1 file (hàm chạy trong từng thread)
#############################################

def process_file(index, item):
    master_commits = get_commits(f"{PRODUCTION}..{MASTER}", item["path"])
    prd_commits = get_commits(f"{MASTER}..{PRODUCTION}", item["path"])

    last_master = f'{master_commits[0]["short"]} {master_commits[0]["message"]}' if master_commits else ""
    last_prd = f'{prd_commits[0]["short"]} {prd_commits[0]["message"]}' if prd_commits else ""

    master_text = "\n".join(
        f'{c["short"]} | {c["author"]} | {c["date"]} | {c["message"]}'
        for c in master_commits
    )
    prd_text = "\n".join(
        f'{c["short"]} | {c["author"]} | {c["date"]} | {c["message"]}'
        for c in prd_commits
    )

    # Chạy diff/blame chi tiết cho M (sửa), A (chỉ có ở PRD), D (bị xóa ở PRD).
    # - M: file có cả 2 phía -> nhiều hunk, mỗi hunk có cả phần xóa/thêm.
    # - D: toàn bộ nội dung nằm ở Master, PRD không có -> 1 hunk "xóa hết"
    #      (vd "@@ -1,35 +0,0 @@"), blame chỉ có phía Master.
    # - A: toàn bộ nội dung nằm ở PRD, Master không có -> 1 hunk "thêm hết"
    #      (vd "@@ -0,0 +1,35 @@"), blame chỉ có phía PRD.
    # Không chạy cho R (rename) vì cần xử lý path khác nhau ở 2 phía, và
    # bỏ qua file binary (git diff sẽ trả "Binary files ... differ", không
    # có hunk nào để parse nên change_blame sẽ tự động rỗng, không lỗi).
    if item["status"] in ("M", "A", "D"):
        diff_content = get_diff_content(item["path"])
        change_blame = get_line_level_blame(item["path"])
    else:
        diff_content = ""
        change_blame = ""

    row = [
        item["module"], item["file"], item["status"],
        len(master_commits), len(prd_commits),
        last_master, last_prd,
        master_text, prd_text,
        diff_content,
        change_blame,
        "",
    ]
    return index, row


#############################################
# Main — chạy song song bằng ThreadPoolExecutor
#############################################

def main():
    files = get_changed_files()
    total = len(files)
    print(f"Tổng số file khác biệt: {total}")

    results = [None] * total
    done_count = 0
    lock = threading.Lock()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(process_file, i, item): i
            for i, item in enumerate(files)
        }

        for future in as_completed(futures):
            index, row = future.result()
            results[index] = row

            with lock:
                done_count += 1
                if done_count % 10 == 0 or done_count == total:
                    print(f"Đã xử lý {done_count}/{total} file...")

    # Ghi ra Excel theo đúng thứ tự file gốc (không phụ thuộc thread nào xong trước)
    wb = Workbook()
    ws = wb.active
    ws.title = "Audit"

    ws.append([
        "Module", "File", "Status",
        "Master Count", "PRD Count",
        "Last Master", "Last PRD",
        "Master Commits", "PRD Commits",
        "Diff_Content",
        "Change_Blame_By_Hunk",
        "Decision",
    ])

    for row in results:
        ws.append(row)

    wb.save("git_branch_audit_extended.xlsx")
    print("Done.")


if __name__ == "__main__":
    main()