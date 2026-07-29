from odoo import http
from odoo.http import request
import requests
import json, io
import re
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.worksheet.properties import WorksheetProperties, Outline
from .op_token import buildAuthHeader

PM_BASE_URL = "https://pm.aum.edu.vn"

class WeekReportController(http.Controller):

    @http.route(
        '/work_packages',
        type='json',
        auth='user',
        csrf=False
    )
    def fetch_tasks(self, field=None, team=None, group=None, year=None, month=None, week=None, time=None, page_size=100, offset=1):
        try:
            user = request.env.user
            headers = buildAuthHeader(user)
            parts = []
            if group:
                parts.append(f"T{group}")
            if team:
                parts.append(team)
            if year:
                parts.append(f"Y{year}")
            if month:
                parts.append(f"M{month}")
            if week:
                parts.append(f"W{week}")
            if time:
                parts.append(f"{time}")

            filter_value = "_".join(parts)

            url = f"{PM_BASE_URL}/api/v3/work_packages?filters=[{{\"{field}\":{{\"operator\":\"~\",\"values\":[\"{filter_value}\"]}}}}]&offset={offset}&pageSize={page_size}&groupBy=project"
            r = requests.get(url, headers=headers)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            return request.make_response(json.dumps({"error": str(e)}), headers=[('Content-Type', 'application/json')])

    @http.route(
        '/pull_requests',
        type='json',
        auth='user',
        csrf=False
    )
    def fetch_pull_requests(self, url):
        try:
            user = request.env.user
            headers = buildAuthHeader(user)
            url = f"{PM_BASE_URL}{url}"

            r = requests.get(url, headers=headers)
            r.raise_for_status()
            data = r.json()
            pr_elements = data.get("_embedded", {}).get("elements", [])
            links = set(el.get("htmlUrl") for el in pr_elements if el.get("htmlUrl"))
            return {"links": list(links)}
        except Exception as e:
            return request.make_response(json.dumps({"error": str(e)}), headers=[('Content-Type', 'application/json')])

    ''' Xuất Excel báo cáo tháng '''
    @http.route('/work_packages/excel', type='http', auth='user', methods=['POST'], csrf=False)
    def export_excel(self, **kwargs):
        try:
            data = json.loads(request.httprequest.data or '{}')
            team = data.get("team")
            year = data.get("year")
            month = data.get("month")
            totalProjects = data.get("totalProjects")
            totalTasks = data.get("totalTasks")
            totalTargets = data.get("totalTargets")
            totalMD = data.get("totalMD")
            totalScore = data.get("totalScore")
            rows = data.get("rows", [])

            wb = Workbook()
            ws = wb.active
            ws.title = "Báo cáo Task"

            # --- Tiêu đề ---
            title = f"Báo cáo task {team}_Y{year}_M{month}"
            ws.merge_cells("A1:J1")
            ws["A1"] = title
            ws["A1"].font = Font(size=14, bold=True)
            ws["A1"].alignment = Alignment(horizontal="center")

            # --- Header ---
            headers = [
                "Dự án", "Loại", "Mục tiêu", "M/D", "Điểm",
                "Deadline", "Tuần", "Trạng thái", "Phát sinh", "Ghi chú"
            ]
            ws.append(headers)

            # --- Định dạng header ---
            header_fill = PatternFill(start_color="FFE600", end_color="FFE600", fill_type="solid")
            border_style = Border(
                left=Side(style="thin"),
                right=Side(style="thin"),
                top=Side(style="thin"),
                bottom=Side(style="thin")
            )
            for cell in ws[2]:
                cell.font = Font(bold=True)
                cell.fill = header_fill
                cell.border = border_style
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

            # --- Dữ liệu ---
            start_data_row = ws.max_row + 1
            for r in rows:
                ws.append([
                    r.get("displayTitle") or r.get("_links", {}).get("project", {}).get("title", ""),
                    r.get("_links", {}).get("customField117", {}).get("title", ""),
                    r.get("subject", ""),
                    r.get("customField118", "0"),
                    r.get("customField18", ""),
                    "-".join(reversed(r["dueDate"].split("-"))) if r.get("dueDate") else "",
                    r.get("customField104", ""),
                    r.get("_links", {}).get("status", {}).get("title", ""),
                    "Có" if r.get("customField102") else "Không",
                    r.get("customField103", "")
                ])

            # --- Gán outline level cho từng dòng ---
            ws.sheet_properties = WorksheetProperties(outlinePr=Outline(summaryBelow=False))
            for i, task in enumerate(rows, start=start_data_row):
                level = int(task.get("level", 0))
                ws.row_dimensions[i].outlineLevel = level

            # --- Dòng cuối ---
            ws.append([
                totalProjects, "",
                f"Mục tiêu: {totalTargets}, Tasks: {totalTasks - totalTargets}",
                totalMD, totalScore, "", "", "", "", ""
            ])
            total_row_idx = ws.max_row
            for cell in ws[total_row_idx]:
                cell.font = Font(bold=True)
                cell.fill = header_fill
                cell.border = border_style
                cell.alignment = Alignment(horizontal="center", vertical="center")

            # --- Border + wrap text cho toàn bộ dữ liệu ---
            for row in ws.iter_rows(min_row=3, max_row=ws.max_row-1, min_col=1, max_col=ws.max_column):
                for cell in row:
                    cell.border = border_style
                    cell.alignment = Alignment(wrap_text=True, vertical="center")

            # --- Độ rộng cột (theo hàng đầu tiên) ---
            first_data_row = ws[3] if ws.max_row >= 3 else []
            for cell in first_data_row:
                column = cell.column_letter
                content_length = len(str(cell.value)) if cell.value else 10
                ws.column_dimensions[column].width = min(content_length + 5, 100)

            # --- Cố định dòng header ---
            ws.freeze_panes = "A3"

            # --- Xuất file ---
            file_stream = io.BytesIO()
            wb.save(file_stream)
            file_stream.seek(0)

            filename = f"Bao_cao_task_{team}_Y{year}_M{month}.xlsx"
            headers = [
                ("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
                ("Content-Disposition", f'attachment; filename="{filename}"'),
            ]
            return request.make_response(file_stream.read(), headers=headers)
        except Exception as e:
            return request.make_response(
                f"Lỗi tạo file Excel: {str(e)}",
                headers=[("Content-Type", "text/plain")]
            )

    ''' Hàm lấy task tạo phiếu KPI '''
    @http.route(
        '/work_packages/kpi',
        type='json',
        auth='user',
        csrf=False
    )
    def fetch_kpi_tasks(self, dev_id=None, start_date=None, end_date=None, page_size=100, offset=1):
        try:
            # user = request.env.user
            # headers = buildAuthHeader(user)
            url = f"""{PM_BASE_URL}/api/v3/work_packages?filters=[{{"assignee": {{"operator": "=", "values": {dev_id}}}}},{{"cf90": {{"operator": "<>d", "values": ["{start_date}", "{end_date}"]}}}}]&offset={offset}&pageSize={page_size}&groupBy=project"""

            headers = {
                "Authorization": "Basic YXBpa2V5OmM4NGNjZmZjMDYwOTRkMzc1MWQwNTVmZmQ2YjRiMjIwZGJlNmQwYThjMGUyYzcyYTU2MTNlZjcyMTUxYzcwZDU=",
            }

            r = requests.get(url, headers=headers)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            return request.make_response(json.dumps({"error": str(e)}), headers=[('Content-Type', 'application/json')])

    ''' Xuất Excel phiếu KPI '''
    @http.route('/kpi_ticket/excel', type='http', auth='user', methods=['POST'], csrf=False)
    def kpi_export_excel(self, **kwargs):
        try:
            data = json.loads(request.httprequest.data or '{}')
            dev_name = data.get("dev_name")
            rows = data.get("rows", [])

            wb = Workbook()
            ws = wb.active
            ws.title = "Task KPI"

            # --- Tiêu đề ---
            title = f"Tổng hợp task của {dev_name}"
            ws.merge_cells("A1:H1")
            ws["A1"] = title
            ws["A1"].font = Font(size=14, bold=True)
            ws["A1"].alignment = Alignment(horizontal="center")

            # --- Header ---
            headers = [
                "Dự án", "Tên nhiệm vụ", "Loại task", "Độ khó", "Deadline",
                "Ngày hoàn thành thực tế", "Thời gian thực hiện", "Task BUG"
            ]
            ws.append(headers)

            # --- Định dạng header ---
            header_fill = PatternFill(start_color="FFE600", end_color="FFE600", fill_type="solid")
            border_style = Border(
                left=Side(style="thin"),
                right=Side(style="thin"),
                top=Side(style="thin"),
                bottom=Side(style="thin")
            )
            for cell in ws[2]:
                cell.font = Font(bold=True)
                cell.fill = header_fill
                cell.border = border_style
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

            # --- Dữ liệu ---
            for r in rows:
                # Tính thời gian spentTime
                spent_time = r.get("spentTime")
                if spent_time:
                    m = re.match(r"^P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", spent_time)
                    if m:
                        days = int(m.group(1) or 0)
                        hours = int(m.group(2) or 0)
                        minutes = int(m.group(3) or 0)
                        seconds = int(m.group(4) or 0)
                        total_hours = days * 24 + hours + minutes / 60 + seconds / 3600
                    else:
                        total_hours = 0
                else:
                    total_hours = 0

                ws.append([
                    r.get("_links", {}).get("project", {}).get("title", ""),
                    r.get("subject", ""),
                    r.get("_links", {}).get("customField117", {}).get("title", ""),
                    r.get("customField18", ""),
                    "-".join(reversed(r["dueDate"].split("-"))) if r.get("dueDate") else "",
                    "-".join(reversed(r["customField90"].split("-"))) if r.get("customField90") else "",
                    f"{round(total_hours, 2)}h",
                    "BUG" if "bug" in r.get("_links", {}).get("type", {}).get("title", "").lower() else ""
                ])

            # --- Border + wrap text cho toàn bộ dữ liệu ---
            for row in ws.iter_rows(min_row=3, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
                for cell in row:
                    cell.border = border_style
                    if cell.column >= 3:
                        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                    else:
                        cell.alignment = Alignment(vertical="center", wrap_text=True)

            # --- Độ rộng cột (theo hàng đầu tiên) ---
            first_data_row = ws[3] if ws.max_row >= 3 else []
            for cell in first_data_row:
                column = cell.column_letter
                content_length = len(str(cell.value)) if cell.value else 10
                ws.column_dimensions[column].width = min(content_length + 5, 100)

            # --- Cố định dòng header ---
            ws.freeze_panes = "A3"

            # --- Xuất file ---
            buf = io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            headers = [
                ("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
                ("Content-Disposition", f'attachment; filename="export.xlsx"'),
            ]
            return request.make_response(buf.read(), headers=headers)
        except Exception as e:
            return request.make_response(
                f"Lỗi tạo file Excel: {str(e)}",
                headers=[("Content-Type", "text/plain")]
            )

    @http.route('/work_package', type='json', auth='user', csrf=False)
    def view_work_package(self, task_id):
        try:
            user = request.env.user
            headers = buildAuthHeader(user)
            url = f"{PM_BASE_URL}/api/v3/work_packages/{task_id}"

            response = requests.get(url, headers=headers)
            if response.status_code != 200:
                return {'error': f"Lỗi khi lấy thông tin task {task_id}"}
            task_data = response.json()
            lock_version = task_data['lockVersion']
            custom_field_122 = task_data['_links'].get('customField122', [])

            return {
                'lockVersion': lock_version,
                'customField122': custom_field_122
            }
        except Exception as e:
            return request.make_response(json.dumps({"error": str(e)}), headers=[('Content-Type', 'application/json')])


    @http.route('/work_package/update', type='json', auth='user', csrf=False)
    def work_package_update(self, task_id, patch_data):
        try:
            user = request.env.user
            headers = buildAuthHeader(user)
            headers['Content-Type'] = "application/json"
            url = f"{PM_BASE_URL}/api/v3/work_packages/{task_id}"

            response = requests.patch(url, headers=headers, json=patch_data)

            if response.status_code != 200:
                return {'status': 500, 'message': f"Cập nhật task {task_id} thất bại, mã lỗi: {response.status_code}"}
        except requests.exceptions.RequestException as e:
            # Xử lý lỗi kết nối hoặc lỗi yêu cầu
            return {'status': 500, 'message': f"Lỗi khi kết nối với OpenProject: {str(e)}"}
        except Exception as e:
            # Xử lý các lỗi khác (chẳng hạn như lỗi parsing JSON)
            return {'status': 500, 'message': f"Lỗi hệ thống: {str(e)}"}
