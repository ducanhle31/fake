from datetime import datetime, time
import pytz
from odoo import models, fields, api
from odoo.exceptions import UserError
import io
import xlsxwriter
import base64
import logging
from collections import defaultdict

_logger = logging.getLogger(__name__)

class UserActivityWizard(models.TransientModel):
    _name = 'th.user.activity.wizard'
    _description = 'User Activity Report Wizard'

    model_id = fields.Many2one('ir.model', string='Chọn Model', required=True, domain=[('transient', '=', False)])
    department_id = fields.Many2one('hr.department', string='Chọn phòng ban')

    def _default_start_datetime(self):
        tz = pytz.timezone('Asia/Ho_Chi_Minh')
        local_dt = tz.localize(datetime.combine(datetime.now().date(), time(8, 0)))
        return local_dt.astimezone(pytz.UTC).replace(tzinfo=None)

    def _default_end_datetime(self):
        tz = pytz.timezone('Asia/Ho_Chi_Minh')
        local_dt = tz.localize(datetime.combine(datetime.now().date(), time(17, 0)))
        return local_dt.astimezone(pytz.UTC).replace(tzinfo=None)

    start_datetime = fields.Datetime(string="Thời gian bắt đầu", default=_default_start_datetime, required=True)
    end_datetime = fields.Datetime(string="Thời gian kết thúc", default=_default_end_datetime, required=True)
    result_ids = fields.One2many('th.user.activity.result', 'wizard_id', string="Kết Quả")

    excel_file = fields.Binary(string="File Excel", readonly=True)
    excel_filename = fields.Char(string="Tên File")

    def action_export_excel(self):
        self.ensure_one()

        tz = pytz.timezone('Asia/Ho_Chi_Minh')
        start_datetime = self.start_datetime
        end_datetime = self.end_datetime
        model = self.model_id.model
        table = model.replace('.', '_')

        # --- Get user list ---
        domain = [('share', '=', False)]
        if self.department_id:
            domain += [('employee_ids.department_id', '=', self.department_id.id)]
        users = self.env['res.users'].search(domain)
        user_ids = tuple(users.ids) or (0,)

        # --- Query: Hành động tạo trên hệ thống ---
        query_create = f'''
            SELECT create_uid, COUNT(*) AS create_count, MAX(create_date) AS last_action
            FROM {table}
            WHERE create_uid IN %s AND create_date BETWEEN %s AND %s
            GROUP BY create_uid
        '''
        self._cr.execute(query_create, (user_ids, start_datetime, end_datetime))
        create_data = {row[0]: {'count': row[1], 'last': row[2]} for row in self._cr.fetchall()}

        # --- Query: Hành động sửa trên hệ thống ---
        query_write = f'''
            SELECT write_uid, COUNT(*) AS write_count, MAX(write_date) AS last_action
            FROM {table}
            WHERE write_uid IN %s AND write_date BETWEEN %s AND %s
            GROUP BY write_uid
        '''
        self._cr.execute(query_write, (user_ids, start_datetime, end_datetime))
        write_data = {row[0]: {'count': row[1], 'last': row[2]} for row in self._cr.fetchall()}

        # --- Query: Hành động sửa được ghi trong mail_message trên hệ thống ---
        query_mail = '''
            SELECT ru.id AS user_id, COUNT(*) AS msg_count, MAX(m.date) AS last_action
            FROM mail_message m
            JOIN res_users ru ON ru.partner_id = m.author_id
            WHERE m.model = %s AND ru.id IN %s AND m.date BETWEEN %s AND %s
            GROUP BY ru.id
        '''
        self._cr.execute(query_mail, (model, user_ids, start_datetime, end_datetime))
        mail_data = {row[0]: {'count': row[1], 'last': row[2]} for row in self._cr.fetchall()}

        # --- Query: Ngày hoạt động ---
        # query_days = f'''
        #     SELECT user_id, COUNT(DISTINCT DATE(action_time)) AS active_days FROM (
        #         SELECT create_uid AS user_id, create_date AS action_time FROM {table}
        #         WHERE create_uid IN %s AND create_date BETWEEN %s AND %s
        #         UNION
        #         SELECT write_uid, write_date FROM {table}
        #         WHERE write_uid IN %s AND write_date BETWEEN %s AND %s
        #         UNION
        #         SELECT ru.id, m.date FROM mail_message m
        #         JOIN res_users ru ON ru.partner_id = m.author_id
        #         WHERE m.model = %s AND ru.id IN %s AND m.date BETWEEN %s AND %s
        #     ) AS combined
        #     GROUP BY user_id
        # '''
        # self._cr.execute(query_days, (user_ids, start_datetime, end_datetime,
        #                               user_ids, start_datetime, end_datetime,
        #                               model, user_ids, start_datetime, end_datetime))
        # days_data = dict(self._cr.fetchall())

        # --- Merge data ---
        data = []
        for user in users:
            uid = user.id
            total = 0
            last_times = []

            for source in (create_data, write_data, mail_data):
                if uid in source:
                    total += source[uid]['count']
                    if source[uid]['last']:
                        last_times.append(source[uid]['last'])

            last_action = max(last_times) if last_times else None
            inactive_time = None
            inactive_hours = None
            if last_action:
                end_of_day = datetime.combine(last_action.date(), time(hour=10, minute=0))
                delta = end_of_day - last_action
                if delta.total_seconds() > 0:
                    total_seconds = int(delta.total_seconds())
                    inactive_hours = total_seconds / 3600
                    hours, remainder = divmod(total_seconds, 3600)
                    minutes, seconds = divmod(remainder, 60)
                    inactive_time = f"{hours}:{minutes}:{seconds}"
                else:
                    inactive_hours = 0

            emp = user.employee_ids[:1]
            data.append({
                'center': emp.department_id.master_department_id.name if emp.department_id.master_department_id else '',
                'department': emp.department_id.name if emp.department_id else '',
                'username': user.name or user.login,
                'total_actions': total,
                'last_action': last_action,
                'inactive_time': inactive_time,
                'inactive_hours': inactive_hours,
            })

        if not data:
            raise UserError("Không có dữ liệu để xuất!")

        # --- Export Excel ---
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet("User Activity")

        title_format = workbook.add_format({'bold': True, 'align': 'center', 'font_size': 12})
        header_format = workbook.add_format({'bold': True, 'align': 'center', 'border': 1, 'bg_color': '#C9DAF8'})
        normal_format = workbook.add_format({'border': 1})
        total_format = workbook.add_format({'bold': True, 'align': 'center', 'border': 1, 'bg_color': '#C9DAF8'})

        # Set độ rộng cột
        sheet.set_column("A:A", 30)  # Trung tâm
        sheet.set_column("B:B", 30)  # Phòng ban
        sheet.set_column("C:C", 25)  # Người dùng / Tổng nhân sự
        sheet.set_column("D:D", 25)  # Số lượt thao tác trung bình
        sheet.set_column("E:E", 25)  # Thời gian thao tác gần nhất
        sheet.set_column("F:F", 25)  # Thời gian không thao tác

        start_local = start_datetime.replace(tzinfo=pytz.UTC).astimezone(tz).replace(tzinfo=None)
        end_local = end_datetime.replace(tzinfo=pytz.UTC).astimezone(tz).replace(tzinfo=None)

        sheet.merge_range("A1:F1", f"Báo Cáo Người Dùng Hệ Thống Module {self.model_id.name}", title_format)
        sheet.merge_range("A2:F2", f"Từ {start_local.strftime('%H:%M:%S')} ngày {start_local.strftime('%d/%m/%Y')} "
                                   f"đến {end_local.strftime('%H:%M:%S')} ngày {end_local.strftime('%d/%m/%Y')}", title_format)

        headers = ["Trung tâm", "Phòng ban", "Tổng nhân sự", "Số lượt thao tác trung bình", "Thời gian thao tác gần nhất",
                   "Thời gian không thao tác"]
        for col, header in enumerate(headers):
            sheet.write(3, col, header, header_format)

        for rec in data:
            rec['center'] = rec['center'] or 'Unknown'

        # Nhóm theo Trung tâm
        center_group = defaultdict(list)
        for rec in data:
            center_group[rec['center']].append(rec)
        for key in center_group:
            center_group[key].sort(key=lambda r: (r['center'], r['department'], r['username']))

        row = 4
        for center, records in center_group.items():
            total_users = len(records)
            avg_actions = round(sum(r['total_actions'] for r in records) / total_users, 2) if total_users else 0
            avg_idle = round(sum(r['inactive_hours'] or 0 for r in records) / total_users, 2) if total_users else 0

            for rec in records:
                last_action = ''
                if rec['last_action']:
                    utc_dt = rec['last_action']
                    if utc_dt.tzinfo is None:
                        utc_dt = utc_dt.replace(tzinfo=pytz.UTC)
                    last_action = utc_dt.astimezone(tz).strftime('%d/%m/%Y %H:%M:%S')

                sheet.write(row, 0, center, normal_format)
                sheet.write(row, 1, rec['department'], normal_format)
                sheet.write(row, 2, rec['username'], normal_format)
                sheet.write(row, 3, rec['total_actions'], normal_format)
                sheet.write(row, 4, last_action, normal_format)
                sheet.write(row, 5, f"{rec['inactive_time']}" if rec['inactive_time'] is not None else '', normal_format)
                sheet.set_row(row, None, None, {'level': 1, 'hidden': True})
                row += 1

            sheet.write(row, 0, center, header_format)
            sheet.write(row, 1, '', header_format)
            sheet.write(row, 2, total_users, header_format)
            sheet.write(row, 3, avg_actions, header_format)
            sheet.write(row, 4, '', header_format)
            sheet.write(row, 5, avg_idle, header_format)
            row += 1

        workbook.close()
        output.seek(0)
        self.excel_file = base64.b64encode(output.getvalue())
        self.excel_filename = "Thong_Ke_Hoat_Dong.xlsx"

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/?model=th.user.activity.wizard&id={self.id}&field=excel_file&filename_field=excel_filename&download=true',
            'target': 'self',
        }