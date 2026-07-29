from odoo import http
from odoo.http import request
import requests
import json, io, openpyxl, base64
import asyncio, aiohttp
from collections import defaultdict
from .op_token import buildAuthHeader
from .main import PM_BASE_URL

class WorkPackage(http.Controller):

    @http.route(
        '/work_package/create',
        type='json',
        auth='user',
        csrf=False
    )
    def work_package_create(self, **kwargs):
        try:
            user = request.env.user
            headers = buildAuthHeader(user)

            data = kwargs or {}
            subject = data.get("subject")
            description = data.get("description", "")
            startDate = data.get("startDate")
            dueDate = data.get("dueDate")
            customField104 = data.get("customField104")
            type_id = data.get("type_id")
            status_id = data.get("status_id")
            project_id = data.get("project_id")
            assignee_id = data.get("assignee_id")
            responsible_id = data.get("responsible_id")
            customField102 = data.get("customField102")
            parent_id = data.get("parent_id")

            # ---------- build payload ----------
            payload = {
                "subject": subject,
                "description": {"raw": description},
                "scheduleManually": False,
                "_links": {
                    "type": {"href": f"/api/v3/types/{type_id}"},
                    "status": {"href": f"/api/v3/statuses/{status_id}"},
                    "project": {"href": f"/api/v3/projects/{project_id}"}
                }
            }
            if assignee_id:
                payload["_links"]["assignee"] = {"href": f"/api/v3/users/{assignee_id}"}
            if responsible_id:
                payload["_links"]["responsible"] = {"href": f"/api/v3/users/{responsible_id}"}
            if startDate:
                payload["startDate"] = startDate
            if dueDate:
                payload["dueDate"] = dueDate
            if customField104:
                payload["customField104"] = customField104
            if customField102:
                payload["customField102"] = customField102
            if parent_id:
                payload["_links"]["parent"] = {"href": f"/api/v3/work_packages/{parent_id}"}

            # ---------- call OP API ----------
            url = f"{PM_BASE_URL}/api/v3/work_packages"
            r = requests.post(url, headers=headers, json=payload)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            return request.make_response(json.dumps({"error": str(e)}), headers=[('Content-Type', 'application/json')])

    @http.route('/project', type='json', auth='user', csrf=False)
    def project_get(self):
        try:
            user = request.env.user
            headers = buildAuthHeader(user)

            url = f"{PM_BASE_URL}/api/v3/projects"
            projects = []
            page_size = 100
            offset = 1
            while True:
                params = {
                    "pageSize": page_size,
                    "offset": offset,
                }
                r = requests.get(url=url, headers=headers, params=params)
                r.raise_for_status()
                data = r.json()
                total = data.get('total')
                for p in data.get("_embedded", {}).get("elements", []):
                    projects.append({
                        "id": p.get("id"),
                        "name": p.get("name"),
                    })
                if len(projects) == total:
                    break
                offset += 1
            return { "error": False, "projects": projects }
        except Exception as e:
            return request.make_response(json.dumps({"error": str(e)}), headers=[('Content-Type', 'application/json')])

    @http.route('/type', type='json', auth='user', csrf=False)
    def type_get(self):
        try:
            user = request.env.user
            headers = buildAuthHeader(user)

            url = f"{PM_BASE_URL}/api/v3/types"
            r = requests.get(url, headers=headers)
            r.raise_for_status()
            data = r.json()

            types = []
            for t in data.get("_embedded", {}).get("elements", []):
                types.append({
                    "id": t.get("id"),
                    "name": t.get("name"),
                })

            return {"error": False, "types": types}
        except Exception as e:
            return request.make_response(json.dumps({"error": str(e)}), headers=[('Content-Type', 'application/json')])

    @http.route('/status', type='json', auth='user', csrf=False)
    def status_get(self):
        try:
            user = request.env.user
            headers = buildAuthHeader(user)

            url = f"{PM_BASE_URL}/api/v3/statuses"
            r = requests.get(url, headers=headers)
            r.raise_for_status()
            data = r.json()

            statuses = []
            for s in data.get("_embedded", {}).get("elements", []):
                statuses.append({
                    "id": s.get("id"),
                    "name": s.get("name"),
                })

            return {"error": False, "statuses": statuses}
        except Exception as e:
            return request.make_response(json.dumps({"error": str(e)}), headers=[('Content-Type', 'application/json')])

    @http.route('/work_packages/import', type='json', auth='user', csrf=False)
    def import_tasks(self, **kwargs):
        # Chạy hàm async trong asyncio.run() để tránh cảnh báo về coroutine
        result = asyncio.run(self.import_tasks_async(**kwargs))
        return result

    async def import_tasks_async(self, **kwargs):
        try:
            # Lấy file Excel từ request
            file_data = kwargs.get('file')  # Lấy file từ dữ liệu request
            project_data = kwargs.get('project_data')
            type_data = kwargs.get('type_data')
            status_data = kwargs.get('status_data')
            user_data = kwargs.get('user_data')

            # ---- Tạo mapping name -> id (lower-case để tránh lỗi nhập liệu) ----
            project_map = {p["name"].strip().lower(): p["id"] for p in project_data}
            type_map = {t["name"].strip().lower(): t["id"] for t in type_data}
            status_map = {s["name"].strip().lower(): s["id"] for s in status_data}
            user_map = {u["name"].strip().lower(): u["id"] for u in user_data}
            if not file_data:
                return {"error": True, "message": "Không có file được upload"}

            # Giải mã file từ base64
            file_data = base64.b64decode(file_data)
            file = io.BytesIO(file_data)
            workbook = openpyxl.load_workbook(file)
            sheet = workbook.active

            tasks = []

            # Duyệt qua từng dòng trong sheet
            for index, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):  # Bỏ qua dòng header
                if not row[3]:  # subject bắt buộc
                    return {"error": True, "message": f"Dòng {index}: Thiếu tên task"}

                # xử lý name --> id
                project_name = (row[1] or "").strip().lower()
                type_name = (row[2] or "").strip().lower()
                status_name = (row[4] or "").strip().lower()
                assignee_name = (row[8] or "").strip().lower()
                responsible_name = (row[9] or "").strip().lower()

                project_id = project_map.get(project_name)
                type_id = type_map.get(type_name)
                status_id = status_map.get(status_name)
                assignee_id = user_map.get(assignee_name)
                responsible_id = user_map.get(responsible_name)

                # validate các field bắt buộc
                if not project_id:
                    return {"error": True, "message": f"Dòng {index}: Dự án '{row[1]}' không tồn tại"}
                if not type_id:
                    return {"error": True, "message": f"Dòng {index}: Loại '{row[2]}' không tồn tại"}
                if not status_id:
                    return {"error": True, "message": f"Dòng {index}: Trạng thái '{row[4]}' không tồn tại"}

                task = {
                    "project": project_id,  # Dự án
                    "type": type_id,  # Loại
                    "subject": row[3],  # Tên task
                    "status": status_id,  # Trạng thái
                    "parent": row[5] or "", # ID Task cha
                    "customField102": (row[6] or "").lower() == "có",  # Phát sinh
                    "description": row[7] or "",  # Mô tả
                    "assignee": assignee_id,  # Người phân công
                    "responsible": responsible_id,  # Trách nhiệm
                    "customField104": row[10],  # Đội/thời gian
                    "startDate": str(row[11]) if row[11] else None,  # Ngày bắt đầu
                    "dueDate": str(row[12]) if row[12] else None,  # Ngày kết thúc
                }
                tasks.append(task)
            # Lưu tất cả task vào hệ thống
            success, error = await self.create_tasks(tasks)
            if error:
                return {"error": True, "message": error}

            return {"error": False, "message": "Đã tạo tất cả task thành công"}
        except Exception as e:
            return {"error": True, "message": str(e)}

    async def create_tasks(self, tasks):
        error_message = None

        no_parent_tasks = []
        parent_tasks_map = defaultdict(list)

        for task in tasks:
            if task["parent"]:
                parent_tasks_map[task["parent"]].append(task)
            else:
                no_parent_tasks.append(task)

        async with aiohttp.ClientSession() as session:
            if no_parent_tasks:
                responses = await asyncio.gather(
                    *[
                        self.create_task_in_system_async(session, task)
                        for task in no_parent_tasks
                    ],
                    return_exceptions=True
                )
                for res in responses:
                    if isinstance(res, Exception):
                        error_message = str(res)
                        break
                    if res.get("error"):
                        error_message = res["message"]
                        break
            if error_message:
                return False, error_message

            for parent_id, tasks in parent_tasks_map.items():
                for task in tasks:
                    res = await self.create_task_in_system_async(session, task)
                    if res.get("error"):
                        return False, res["message"]
        return True, None

    async def create_task_in_system_async(self, session, data):
        try:
            user = request.env.user
            headers = buildAuthHeader(user)
            payload = {
                "subject": data["subject"],
                "description": {"raw": data["description"]},
                "scheduleManually": False,
                "_links": {
                    "type": {"href": f"/api/v3/types/{data['type']}"},
                    "status": {"href": f"/api/v3/statuses/{data['status']}"},
                    "project": {"href": f"/api/v3/projects/{data['project']}"},
                },
            }
            if data['assignee']:
                payload["_links"]["assignee"] = {"href": f"/api/v3/users/{data['assignee']}"}
            if data['responsible']:
                payload["_links"]["responsible"] = {"href": f"/api/v3/users/{data['responsible']}"}
            if data['startDate']:
                payload["startDate"] = data['startDate']
            if data['dueDate']:
                payload["dueDate"] = data['dueDate']
            if data['customField104']:
                payload["customField104"] = data['customField104']
            if data['customField102']:
                payload["customField102"] = data['customField102']
            if data['parent']:
                payload["_links"]["parent"] = {"href": f"/api/v3/work_packages/{data['parent']}"}

            url = f"{PM_BASE_URL}/api/v3/work_packages"

            async with session.post(url, json=payload, headers=headers) as response:
                response.raise_for_status()
                return await response.json()
        except aiohttp.ClientError as e:
            return {"error": True, "message": str(e)}
