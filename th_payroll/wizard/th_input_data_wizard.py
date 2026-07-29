import base64
import io
import openpyxl
from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
import re


class ThInputDataWizard(models.TransientModel):
    _name = 'th.input.data.wizard'
    _description = "Wizard Import dữ liệu Payroll"

    file = fields.Binary(string="Tập tin Excel", required=True)
    filename = fields.Char()
    hr_payslip_run_id = fields.Many2one('hr.payslip.run', string='Đợt lương')

    @api.onchange('hr_payslip_run_id')
    def _onchange_hr_payslip_run_id(self):
        """Kiểm tra đợt lương đã có phiếu lương chưa"""
        if self.hr_payslip_run_id and not self.hr_payslip_run_id.slip_ids:
            raise UserError("Đợt lương đã chọn chưa có phiếu lương nào. Vui lòng để trống để thực hiện import.")
    
    def action_import(self):
        """Import dữ liệu Payroll từ file Excel
        - Luồng 1: Không chọn đợt lương, lưu vào bảng chờ th.input.data
        - Luồng 2: Chọn đợt lương, chèn trực tiếp vào Inputs của phiếu lương và lưu vào bảng chờ đánh dấu là đã xử lý
        """
        if not self.file:
            raise UserError("Vui lòng chọn file Excel.")

        try:
            file_data = base64.b64decode(self.file)
            workbook = openpyxl.load_workbook(io.BytesIO(file_data))
            sheet = workbook.active
        except Exception as e:
            raise UserError("Không thể đọc file Excel")

        # Đọc header → lấy tên cột
        header = [c.value for c in sheet[1]]

        errors = []
        success = 0

        for row_idx, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            if not any(row):
                continue

            try:
                data = self._prepare_input_data(row, header, row_idx)
                if not data:
                    continue

                # Luồng 2: Có chọn đợt lương
                push_success = False
                if self.hr_payslip_run_id:
                    push_success = self._push_row_to_run(self.hr_payslip_run_id, data, row_idx)
                    if push_success:
                        data['th_state'] = 'settled' if self.hr_payslip_run_id.th_run_type == 'settled' else 'advance'
                        success += 1

                input_data = {k: v for k, v in data.items() if not k.startswith('_')}
                self._upsert_input_data(input_data)

                # Đếm success nếu chưa được đếm ở trên
                if not push_success:
                    success += 1
            except Exception as e:
                errors.append(f"Hàng {row_idx}: {str(e)}")

        # Hiển thị kết quả
        if errors:
            msg = f"Đã import {success} dòng thành công.\nLỗi:\n" + "\n".join(errors)
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Kết quả Import',
                    'message': msg,
                    'type': 'warning',
                    'sticky': True,
                }
            }

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công',
                'message': f'Đã import thành công {success} dòng.',
                'type': 'success',
                'next': {'type': 'ir.actions.client', 'tag': 'reload'},
            }
        }

    def _prepare_input_data(self, row, header, row_num):
        """
        Chuẩn bị dữ liệu tạo th.input.data từ một dòng Excel
        """
        row_data = {header[i]: row[i] for i in range(len(header))}

        # --- Tìm nhân viên theo mã ---
        emp_code = str(row_data.get("Mã nhân viên", "")).strip()
        emp = self.env["hr.employee"].search([('registration_number', '=', emp_code)], limit=1)
        if not emp:
            raise ValidationError(f"Mã nhân viên không tồn tại: {emp_code}")

        # --- Tìm loại input ---
        type_code = str(row_data.get("Mã loại nhập liệu", "")).strip()
        input_type = self.env["hr.payslip.input.type"].search([('code', '=', type_code)], limit=1)
        if not input_type:
            raise ValidationError(f"Mã loại nhập liệu không hợp lệ: {type_code}")

        # --- Convert số ---
        def to_float(val, field):
            try:
                return float(val) if val not in (None, "") else 0.0
            except:
                raise ValidationError(f"Cột {field} không đúng định dạng số")

        th_quantity = to_float(row_data.get("Số lượng"), "Số lượng")
        th_price = to_float(row_data.get("Đơn giá"), "Đơn giá")
        if th_quantity < 0:
            raise ValidationError("Cột Số lượng không được nhỏ hơn 0")
        if th_price < 0:
            raise ValidationError("Cột Đơn giá không được nhỏ hơn 0")

        th_total = (th_quantity or 0.0) * (th_price or 0.0)
        period = str(row_data.get("Kỳ lương", "")).strip()

        # Kiểm tra định dạng MM/YYYY
        if not re.match(r"^(0[1-9]|1[0-2])\/\d{4}$", period):
            raise ValidationError(
                f"Dòng {row_num}: Kỳ lương '{period}' không đúng định dạng MM/YYYY."
            )
        return {
            # Dữ liệu cho model chờ th.input.data
            "th_employee_code": emp_code,
            "th_employee_id": emp.id,
            "th_input_type_id": input_type.id,
            "th_quantity": th_quantity,
            "th_price": th_price,
            "th_total": th_total,
            "th_period": period,
            "th_state": 'pending',
            # Dữ liệu phụ trợ cho Luồng 2 (push trực tiếp)
            "_employee_id": emp.id,
            "_input_type_id": input_type.id,
            "_period": period,
            "_amount": th_total,
        }

    def _push_row_to_run(self, run, data, row_num):
        """Chèn trực tiếp một dòng dữ liệu vào Inputs của phiếu lương trong đợt.
        Kiểm tra:
        - Kỳ lương trong file phải khớp với kỳ của đợt lương
        - Phải tìm được phiếu lương của nhân viên trong đợt
        Trả về:
        - True nếu chèn thành công
        - False nếu không tìm thấy phiếu lương của nhân viên (vẫn cho phép lưu vào th.input.data với pending)
        """
        # Tính kỳ lương từ đợt theo định dạng MM/YYYY
        period_from_run = self._format_period_from_date(run.date_start)
        if data.get('_period') != period_from_run:
            raise ValidationError(
                f"Kỳ lương '{data.get('_period')}' không khớp đợt đã chọn '{period_from_run}'."
            )

        # Tìm phiếu lương theo nhân viên trong đợt
        slip = run.slip_ids.filtered(lambda s: s.employee_id.id == data.get('_employee_id'))[:1]
        if not slip:
            # Không tìm thấy phiếu lương, trả về False để báo hiệu lưu với trạng thái pending
            return False

        # Tạo dòng input trên phiếu lương
        amount = data.get('_amount') or 0.0
        input_type_id = data.get('_input_type_id')
        th_quantity = data.get('th_quantity') or 0.0
        input_vals = {
            'payslip_id': slip.id,
            'input_type_id': input_type_id,
            'name': self.env['hr.payslip.input.type'].browse(input_type_id).name,
            'amount': amount,
            'th_quantity': th_quantity,
            'contract_id': slip.contract_id.id if slip.contract_id else False,
        }
        input_line_obj = self.env['hr.payslip.input']
        existed_inputs = input_line_obj.search([
            ('payslip_id', '=', slip.id),
            ('input_type_id', '=', input_type_id),
        ], order='id asc')

        if existed_inputs:
            # Ghi đè dữ liệu cũ để tránh tạo trùng khi import nhiều lần
            existed_inputs[0].write({
                'name': input_vals['name'],
                'amount': input_vals['amount'],
                'th_quantity': input_vals['th_quantity'],
                'contract_id': input_vals['contract_id'],
            })
            if len(existed_inputs) > 1:
                existed_inputs[1:].unlink()
        else:
            input_line_obj.create(input_vals)

        return True

    def _upsert_input_data(self, input_data):
        """Tạo mới hoặc ghi đè dữ liệu chờ theo bộ khóa nhân viên-loại nhập liệu-kỳ lương."""
        input_data_obj = self.env['th.input.data']
        domain = [
            ('th_employee_id', '=', input_data.get('th_employee_id')),
            ('th_input_type_id', '=', input_data.get('th_input_type_id')),
            ('th_period', '=', input_data.get('th_period')),
        ]
        existed_data = input_data_obj.search(domain, limit=1, order='id desc')
        if existed_data:
            existed_data.write(input_data)
        else:
            input_data_obj.create(input_data)

    @api.model
    def _format_period_from_date(self, d):
        """Định dạng kỳ lương từ ngày về MM/YYYY"""
        if not d:
            return False
        if isinstance(d, str):
            year, month, _day = d.split('-')
            return f"{month}/{year}"
        return f"{str(d.month).zfill(2)}/{d.year}"
