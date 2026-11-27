from odoo import api, fields, models, _
from odoo.exceptions import UserError
import base64
import io

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None


class ThLpm3ReportLecturerWizard(models.TransientModel):
    _name = 'th.lpm3.report.lecturer.wizard'
    _description = 'Báo cáo kho giảng viên'

    date_from = fields.Date(string='Từ ngày', required=True, default=fields.Date.context_today)
    date_to = fields.Date(string='Đến ngày', required=True, default=fields.Date.context_today)
    
    file_data = fields.Binary('File báo cáo', readonly=True)
    file_name = fields.Char('Tên file', readonly=True)

    def action_export_excel(self):
        if not xlsxwriter:
            raise UserError(_("Thư viện xlsxwriter chưa được cài đặt. Vui lòng liên hệ Admin."))

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        
        # Format
        title_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#F4B084', 'border': 1, 'font_size': 12
        })
        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#9BC2E6', 'border': 1
        })
        cell_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        text_format = workbook.add_format({'align': 'left', 'valign': 'vcenter', 'border': 1})
        total_format = workbook.add_format({
            'bold': True, 'align': 'left', 'valign': 'vcenter',
            'bg_color': '#9BC2E6', 'border': 1
        })
        total_num_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#9BC2E6', 'border': 1
        })

        # Sheet 1: Dữ liệu tổng hợp
        sheet1 = workbook.add_worksheet('Tổng hợp')
        sheet1.set_column(0, 0, 30)
        sheet1.set_column(1, 1, 20)
        
        date_from_str = self.date_from.strftime('%d/%m/%Y')
        date_to_str = self.date_to.strftime('%d/%m/%Y')
        title_text = f"Báo cáo Kho Giảng Viên\n{date_from_str} đến {date_to_str}"
        sheet1.merge_range('A1:B1', title_text, title_format)
        sheet1.set_row(0, 35)
        
        headers = ['Nhân sự', 'Tổng tạo contact']
        for i, header in enumerate(headers):
            sheet1.write(1, i, header, header_format)
        
        # Lấy TẤT CẢ nhân sự (những người đã từng tạo ít nhất 1 contact trong hệ thống)
        all_lecturers = self.env['th.lpm3.lecturer'].search([])
        all_users = all_lecturers.mapped('create_uid')
        
        # Thống kê ban đầu cho tất cả user (khởi tạo bằng 0)
        stats = {u.name: 0 for u in all_users}
        
        # Lấy data trong khoảng thời gian
        domain = [('create_date', '>=', self.date_from), ('create_date', '<=', self.date_to)]
        lecturers = self.env['th.lpm3.lecturer'].search(domain)
        
        # Đếm số lượng theo người tạo trong khoảng thời gian
        for lec in lecturers:
            uid = lec.create_uid.name
            if uid in stats:
                stats[uid] += 1
            else:
                stats[uid] = 1
            
        row = 2
        total_contacts = 0
        for uid, count in sorted(stats.items(), key=lambda x: x[0]):
            sheet1.write(row, 0, uid, text_format)
            sheet1.write(row, 1, count, cell_format)
            total_contacts += count
            row += 1

        # Tổng cộng
        sheet1.write(row, 0, 'Tổng cộng', total_format)
        sheet1.write(row, 1, total_contacts, total_num_format)

        workbook.close()
        output.seek(0)
        
        file_name = f'Bao_cao_kho_GV.xlsx'
        self.write({
            'file_data': base64.b64encode(output.read()),
            'file_name': file_name,
        })
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm3.report.lecturer.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
