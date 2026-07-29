# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import datetime, date
import io
import xlsxwriter

class ThReceiptExpenditureExportWizard(models.TransientModel):
    _name = 'th.receipt.expenditure.export.wizard'
    _description = 'Wizard xuất báo cáo sổ thu chi'

    data = fields.Binary(string="File", readonly=True)
    filename = fields.Char(string="Tên file", readonly=True, default='bao_cao_so_thu_chi.xlsx')

    @api.model
    def _get_receipts(self):
        ids = self.env.context.get('active_ids') or []
        if not ids:
            raise UserError(_("Vui lòng chọn ít nhất một phiếu thu/chi trong danh sách."))
        receipts = self.env['th.receipt.expenditure.book'].browse(ids)
        # # Kiểm tra có hóa đơn liên kết
        # no_invoice = receipts.filtered(lambda r: not r.th_account_move_id)
        # if no_invoice:
        #     raise UserError(_(
        #         "Các phiếu sau chưa liên kết hóa đơn, không thể xuất:\n- %s"
        #     ) % "\n- ".join(no_invoice.mapped('name')))
        return receipts

    def action_export(self):
        receipts = self._get_receipts()

        # Chuẩn bị workbook
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {'in_memory': True})
        ws = workbook.add_worksheet('BaoCao')

        # Styles
        fmt_header = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'font_size': 12,
            'bg_color': '#F86D05',
            'color': 'white'
        })
        fmt_text   = workbook.add_format({'border': 1})
        fmt_num    = workbook.add_format({'border': 1, 'num_format': '#,##0.00'})
        fmt_date   = workbook.add_format({'border': 1, 'num_format': 'dd/mm/yyyy'})

        headers = [
            'Ngày thanh toán','Sao kê','Mã KH','Mã cơ hội','Họ và tên','Ngày sinh','Nơi Sinh','Lớp',
            'Mã sinh viên','Đơn Hàng','khóa','Ký hiệu ND','Nội dung thu','kỳ','Đối tượng',
            'Ngành','Địa điểm học','Trường','Phiếu thu','TK','Tổng'
        ]
        ws.freeze_panes(1, 0)
        for c, h in enumerate(headers):
            ws.write(0, c, h, fmt_header)

        # Helper function để chuyển đổi ngày
        def convert_to_datetime(date_value):
            if not date_value:
                return None
            if isinstance(date_value, (datetime, date)):
                # Nếu đã là datetime/date object, trả về
                return date_value
            elif isinstance(date_value, str):
                # Nếu là string, parse thành datetime
                try:
                    return datetime.strptime(date_value, '%Y-%m-%d')
                except ValueError:
                    try:
                        return datetime.strptime(date_value, '%Y-%m-%d %H:%M:%S')
                    except ValueError:
                        return None
            return None

        # Ghi dữ liệu
        row = 1
        for rec in receipts:
            inv = rec.th_account_move_id
            # Các field lấy từ hóa đơn theo yêu cầu. Nếu chưa có field tương ứng, để False
            ma_kh          = getattr(inv, 'th_customer_code', False)
            ma_co_hoi = getattr(inv, 'th_apm_lead_name', False) or \
                        getattr(inv, 'th_crm_code_srm', False) or \
                        getattr(inv, 'th_crm_lead_name', False) or \
                        False
            ho_ten         = getattr(inv, 'th_full_name', inv.partner_id.name if inv.partner_id else False)
            ngay_sinh_val  = getattr(inv, 'th_birthday', False)
            noi_sinh       = getattr(inv, 'th_place_of_birth_id', False)
            if noi_sinh:
                noi_sinh_name = noi_sinh.name if hasattr(noi_sinh, 'name') else noi_sinh
            else:
                noi_sinh_name = False
            lop            = getattr(inv, 'th_specialization_class', False)
            ma_sv          = getattr(inv, 'th_student_code', False)
            khoa           = getattr(inv, 'th_srm_class', False)
            ky             = getattr(inv, 'th_semester', False)
            doi_tuong      = getattr(inv, 'th_graduation_system_crm_id', False) or \
                            getattr(inv, 'th_srm_graduation_system_id', False) or \
                            False
            if doi_tuong:
                doi_tuong_name = doi_tuong.name if hasattr(doi_tuong, 'name') else doi_tuong
            else:
                doi_tuong_name = False
            dia_diem_hoc   = getattr(inv, 'th_admissions_station_id', False)
            if dia_diem_hoc:
                dia_diem_hoc_name = dia_diem_hoc.name if hasattr(dia_diem_hoc, 'name') else dia_diem_hoc
            else:
                dia_diem_hoc_name = False
            nganh          = getattr(inv, 'th_crm_major_id', False) or \
                            getattr(inv, 'th_srm_school', False) or \
                            False
            if nganh:
                nganh_name = nganh.name if hasattr(nganh, 'name') else nganh
            else:
                nganh_name = False
            truong         = getattr(inv, 'th_crm_school', False) or \
                            getattr(inv, 'th_srm_major', False) or \
                            False
            if truong:
                truong_name = truong.name if hasattr(truong, 'name') else truong
            else:
                truong_name = False

            # Các trường tạm để False
            ky_hieu_nd     = False
            noi_dung_thu   = False

            # Đơn Hàng = tên hóa đơn
            don_hang       = inv.name or inv.ref or inv.display_name
            # Phiếu thu = tên phiếu
            phieu_thu      = rec.name
            # TK = tên sổ nhật ký
            tk             = rec.th_account_journal_id and rec.th_account_journal_id.name or False
            # Tổng = giá trị trong phiếu thu
            tong           = rec.th_amount or 0.0
            # Ngày thanh toán từ phiếu thu
            ngay_tt_val    = rec.th_accounting_date
            # Nội dung sao kê từ phiếu thu
            sao_ke         = rec.th_content_statement

            values = [
                ngay_tt_val,        # Ngày thanh toán
                sao_ke,             # Sao kê
                ma_kh,              # Mã KH
                ma_co_hoi,          # Mã cơ hội
                ho_ten,             # Họ và tên
                ngay_sinh_val,      # Ngày sinh
                noi_sinh_name,      # Nơi Sinh
                lop,                # Lớp
                ma_sv,              # Mã sinh viên
                don_hang,           # Đơn Hàng
                khoa,               # khóa
                ky_hieu_nd,         # Ký hiệu ND
                noi_dung_thu,       # Nội dung thu
                ky,                 # kỳ
                doi_tuong_name,     # Đối tượng
                nganh_name,         # Ngành
                dia_diem_hoc_name,  # Địa điểm học
                truong_name,        # Trường
                phieu_thu,          # Phiếu thu
                tk,                 # TK
                tong,               # Tổng
            ]

            for col, val in enumerate(values):
                # Date formatting cho cột Ngày thanh toán (0) và Ngày sinh (5)
                if col in (0, 5):
                    dt_obj = convert_to_datetime(val)
                    if dt_obj:
                        ws.write_datetime(row, col, dt_obj, fmt_date)
                    else:
                        ws.write(row, col, val or '', fmt_text)
                elif col == 20:  # Tổng
                    ws.write_number(row, col, float(val or 0.0), fmt_num)
                else:
                    ws.write(row, col, val or '', fmt_text)
            row += 1

        # Auto width
        for c in range(len(headers)):
            ws.set_column(c, c, 16)

        workbook.close()
        buffer.seek(0)
        data = buffer.read()

        # Tạo attachment để tải về
        filename = 'bao_cao_so_thu_chi_%s.xlsx' % fields.Date.today()
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'datas': base64.b64encode(data),
            'res_model': 'th.receipt.expenditure.export.wizard',
            'res_id': self.id,
            'type': 'binary',
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        url = '/web/content/%s?download=1' % attachment.id
        return {
            'type': 'ir.actions.act_url',
            'url': url,
            'target': 'self',
        }

# import base64 đặt cuối để tránh cảnh báo import unused khi chạy kiểm thử
import base64
