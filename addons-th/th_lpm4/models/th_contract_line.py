# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ThLpm4ContractLine(models.Model):
    _name = 'th.lpm4.contract.line'
    _description = 'Chi tiết Giảng viên Hợp đồng LPM4'
    _order = 'id'

    contract_id = fields.Many2one('th.lpm4.contract', string='Hợp đồng', ondelete='cascade', index=True)
    currency_id = fields.Many2one('res.currency', string='Tiền tệ', default=lambda self: self.env.company.currency_id)

    # Thông tin Giảng viên (Đồng bộ từ Kho GV LPM3 theo Mã khách hàng)
    th_lecturer_id = fields.Many2one('th.lpm3.lecturer', string='Giảng viên', required=True, index=True)
    th_customer_code = fields.Char(related='th_lecturer_id.th_customer_code', string='Mã khách hàng', readonly=True, store=True)
    th_lecturer_name = fields.Char(related='th_lecturer_id.name', string='Họ và tên', readonly=True, store=True)
    th_birthday = fields.Date(related='th_lecturer_id.th_birthday', string='Ngày sinh', readonly=True)
    th_degree = fields.Char(related='th_lecturer_id.th_degree_1', string='Bằng cấp', readonly=True)
    th_title = fields.Char(related='th_lecturer_id.th_title', string='Chức danh', readonly=True)
    th_grade_code_id = fields.Many2one('th.lpm3.grade.code', related='th_lecturer_id.th_grade_code_id', string='Mã ngạch', readonly=True)
    th_grade_code = fields.Char(related='th_lecturer_id.th_grade_code_id.th_code', string='Mã ngạch', readonly=True)
    th_work_unit = fields.Char(related='th_lecturer_id.th_work_unit', string='Đơn vị công tác', readonly=True)
    th_phone = fields.Char(related='th_lecturer_id.th_phone_1', string='Số điện thoại', readonly=True)
    th_id_card = fields.Char(related='th_lecturer_id.th_number', string='Căn cước công dân', readonly=True)
    th_id_issue_date = fields.Date(related='th_lecturer_id.th_issue_date', string='Ngày cấp CCCD', readonly=True)
    th_id_issue_place = fields.Char(related='th_lecturer_id.th_issue_place', string='Nơi cấp CCCD', readonly=True)
    th_tax_code = fields.Char(related='th_lecturer_id.th_tax_code', string='Mã số thuế', readonly=True)
    th_email = fields.Char(related='th_lecturer_id.th_email', string='Email', readonly=True)
    th_country_id = fields.Many2one(related='th_lecturer_id.th_country_id', string='Quốc Gia', readonly=True)
    th_state_id = fields.Many2one(related='th_lecturer_id.th_state_id', string='Tỉnh/ Thành phố', readonly=True)
    th_district_id = fields.Many2one(related='th_lecturer_id.th_district_id', string='Quận/ Huyện', readonly=True)
    th_ward_id = fields.Many2one(related='th_lecturer_id.th_ward_id', string='Phường/ Xã', readonly=True)
    th_street = fields.Char(related='th_lecturer_id.th_street', string='Đường phố', readonly=True)
    th_new_country_id = fields.Many2one(related='th_lecturer_id.th_new_country_id', string='Quốc gia (Mới)', readonly=True)
    th_new_state_id = fields.Many2one(related='th_lecturer_id.th_new_state_id', string='Tỉnh/TP (Mới)', readonly=True)
    th_new_ward_id = fields.Many2one(related='th_lecturer_id.th_new_ward_id', string='Phường/Xã (Mới)', readonly=True)
    th_merge_address = fields.Char(related='th_lecturer_id.th_merge_address', string='Địa chỉ sau sáp nhập', readonly=True)
    th_contact_address = fields.Char(related='th_lecturer_id.th_contact_address', string='Địa chỉ liên lạc', readonly=True)
    th_country_tax_id = fields.Many2one(related='th_lecturer_id.th_country_tax_id', string='Quốc Gia (Xuất chứng từ thuế)', readonly=True)
    th_state_tax_id = fields.Many2one(related='th_lecturer_id.th_state_tax_id', string='Tỉnh/ Thành phố (Xuất chứng từ thuế)', readonly=True)
    th_district_tax_id = fields.Many2one(related='th_lecturer_id.th_district_tax_id', string='Quận/ Huyện (Xuất chứng từ thuế)', readonly=True)
    th_ward_tax_id = fields.Many2one(related='th_lecturer_id.th_ward_tax_id', string='Phường/ Xã (Xuất chứng từ thuế)', readonly=True)
    th_tax_address = fields.Char(related='th_lecturer_id.th_tax_address', string='Địa chỉ xuất chứng từ thuế', readonly=True)

    # Tài khoản ngân hàng (Liên kết với res.partner.bank của Giảng viên qua th_partner_id)
    th_partner_id = fields.Many2one('res.partner', related='th_lecturer_id.th_partner_id', string='Đối tác giảng viên', readonly=True, store=True)
    th_bank_id = fields.Many2one(
        'res.partner.bank',
        string='Tài khoản ngân hàng',
        domain="[('partner_id', '!=', False), ('partner_id', '=', th_partner_id)]",
        compute='_compute_th_bank_id',
        store=True,
        readonly=False,
        precompute=True
    )
    th_bank_account = fields.Char(related='th_bank_id.acc_number', string='Tài khoản ngân hàng', readonly=True)
    th_bank_name = fields.Char(related='th_bank_id.bank_id.name', string='Ngân hàng', readonly=True)
    th_bank_branch = fields.Char(related='th_bank_id.th_branch_name', string='Chi nhánh', readonly=True)
    th_profile_status = fields.Selection(related='th_lecturer_id.th_profile_status', string='Tình trạng hồ sơ', readonly=True)

    # Tài chính phân bổ theo từng Giảng viên
    th_contract_percent_value = fields.Char(string='Giá trị % HĐ')
    th_contract_value = fields.Monetary(string='Giá trị HĐ (Điền tay)', currency_field='currency_id', default=0.0)
    th_contract_limit = fields.Monetary(string='Hạn mức HĐ (Điền tay)', currency_field='currency_id', default=0.0)
    th_pit_deduction = fields.Monetary(
        string='Thuế TNCN khấu trừ (10%)',
        currency_field='currency_id',
        compute='_compute_financials',
        store=True,
        help='Tự động tính = 10% * Hạn mức HĐ'
    )
    th_total_payment = fields.Monetary(
        string='Tổng thanh toán',
        currency_field='currency_id',
        compute='_compute_financials',
        store=True,
        help='Tự động tính = Hạn mức HĐ - Thuế TNCN'
    )
    th_note = fields.Char(string='Ghi chú')

    # Methods
    def _is_bank_valid_for_lecturer(self, bank, lecturer):
        if not bank or not lecturer:
            return False
        if bank in lecturer.th_bank_ids:
            return True
        if lecturer.th_partner_id and bank.partner_id == lecturer.th_partner_id:
            return True
        return False

    @api.depends('th_lecturer_id', 'th_lecturer_id.th_partner_id', 'th_lecturer_id.th_bank_ids')
    def _compute_th_bank_id(self):
        for record in self:
            if record.th_lecturer_id and not self._is_bank_valid_for_lecturer(record.th_bank_id, record.th_lecturer_id):
                record.th_bank_id = record.th_lecturer_id.th_bank_ids[:1]
            elif not record.th_lecturer_id:
                record.th_bank_id = False

    @api.onchange('th_lecturer_id')
    def _onchange_th_lecturer_id_bank(self):
        if self.th_lecturer_id:
            if not self._is_bank_valid_for_lecturer(self.th_bank_id, self.th_lecturer_id):
                self.th_bank_id = self.th_lecturer_id.th_bank_ids[:1]
        else:
            self.th_bank_id = False

    @api.depends('th_contract_limit')
    def _compute_financials(self):
        for record in self:
            limit = record.th_contract_limit or 0.0
            pit = limit * 0.10
            record.th_pit_deduction = pit
            record.th_total_payment = limit - pit

    @api.onchange('th_contract_value', 'th_contract_limit')
    def _onchange_financial_values(self):
        lec_name = self.th_lecturer_id.name or self.th_lecturer_name or _('Giảng viên')
        if (self.th_contract_value or 0.0) < 0:
            self.th_contract_value = 0.0
            return {
                'warning': {
                    'title': _('Dữ liệu tài chính không hợp lệ'),
                    'message': _('Giá trị Hợp đồng của giảng viên [%s] không được phép nhập số âm!') % lec_name,
                }
            }
        if (self.th_contract_limit or 0.0) < 0:
            self.th_contract_limit = 0.0
            return {
                'warning': {
                    'title': _('Dữ liệu tài chính không hợp lệ'),
                    'message': _('Hạn mức Hợp đồng của giảng viên [%s] không được phép nhập số âm!') % lec_name,
                }
            }
        if (self.th_contract_value or 0.0) > 0 and (self.th_contract_limit or 0.0) > (self.th_contract_value or 0.0):
            return {
                'warning': {
                    'title': _('Dữ liệu tài chính không hợp lệ'),
                    'message': _(
                        'Hạn mức Hợp đồng (%s đ) của giảng viên [%s] không được lớn hơn Giá trị Hợp đồng (%s đ)!'
                    ) % (f"{self.th_contract_limit:,.0f}", lec_name, f"{self.th_contract_value:,.0f}"),
                }
            }

    @api.constrains('th_contract_value', 'th_contract_limit')
    def _check_financial_values(self):
        for rec in self:
            lec_name = rec.th_lecturer_id.name or rec.th_lecturer_name or _('Giảng viên')
            if (rec.th_contract_value or 0.0) < 0:
                raise ValidationError(_('Giá trị Hợp đồng của giảng viên [%s] không được phép là số âm!') % lec_name)
            if (rec.th_contract_limit or 0.0) < 0:
                raise ValidationError(_('Hạn mức Hợp đồng của giảng viên [%s] không được phép là số âm!') % lec_name)
            if (rec.th_contract_value or 0.0) > 0 and (rec.th_contract_limit or 0.0) > (rec.th_contract_value or 0.0):
                raise ValidationError(_(
                    'Hạn mức Hợp đồng (%s đ) của giảng viên [%s] không được lớn hơn Giá trị Hợp đồng (%s đ)!'
                ) % (f"{rec.th_contract_limit:,.0f}", lec_name, f"{rec.th_contract_value:,.0f}"))

    def _check_contract_lines_editable(self, contracts=None):
        if self.env.context.get('th_initial_creation') or self.env.context.get('install_mode'):
            return
        target_contracts = contracts if contracts is not None else self.mapped('contract_id')
        editable_contract_levels = (False, 'hd00', 'hd01', 'hd02a', 'hd03a', 'hd03b')
        locked_payment_levels = ('tt02b', 'tt05', 'tt06', 'tt07', 'tt08')
        for contract in target_contracts:
            if not contract:
                continue
            if contract.th_approval_2_state == 'approved' or contract.th_level_code not in editable_contract_levels:
                raise ValidationError(_(
                    'Hợp đồng [%s] đã hoàn tất phê duyệt hoặc đã chuyển qua giai đoạn xử lý tiếp theo (%s). '
                    'Không được phép thêm, sửa hoặc xóa thông tin Giảng viên & Tài chính!'
                ) % (contract.display_name or contract.name, contract.th_level_id.th_name or contract.th_level_code))
            locked_payments = contract.th_payment_ids.filtered(
                lambda p: p.th_approval_4_state == 'approved' or p.th_level_code in locked_payment_levels
            )
            if locked_payments:
                raise ValidationError(_(
                    'Phiếu thanh toán liên kết [%s] đã hoàn tất phê duyệt. '
                    'Không được phép chỉnh sửa thông tin Giảng viên & Tài chính trên Hợp đồng!'
                ) % ', '.join(locked_payments.mapped('name')))

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get('th_initial_creation') and not self.env.context.get('install_mode'):
            contract_ids = [v.get('contract_id') for v in vals_list if v.get('contract_id')]
            if contract_ids:
                self._check_contract_lines_editable(self.env['th.lpm4.contract'].browse(contract_ids))
        records = super(ThLpm4ContractLine, self).create(vals_list)
        if not self.env.context.get('th_initial_creation') and not self.env.context.get('install_mode'):
            for line in records:
                if line.contract_id:
                    lec_name = line.th_lecturer_id.name if line.th_lecturer_id else (line.th_lecturer_name or 'Chưa rõ')
                    msg = _("<b>Thêm Giảng viên vào HĐ:</b> %s | Giá trị HĐ: %s | Hạn mức HĐ: %s") % (
                        lec_name,
                        f"{line.th_contract_value:,.0f} đ",
                        f"{line.th_contract_limit:,.0f} đ"
                    )
                    line.contract_id.message_post(body=msg, message_type='comment', subtype_xmlid='mail.mt_note')
        contracts = records.mapped('contract_id')
        if contracts:
            contracts._sync_lines_to_payments()
        return records

    def write(self, vals):
        self._check_contract_lines_editable()
        tracked_changes = {}
        fields_to_track = {
            'th_lecturer_id': 'Giảng viên',
            'th_contract_value': 'Giá trị HĐ',
            'th_contract_limit': 'Hạn mức HĐ',
            'th_bank_id': 'Tài khoản ngân hàng',
            'th_note': 'Ghi chú',
        }
        relevant_fields = [f for f in fields_to_track if f in vals]
        if relevant_fields and not self.env.context.get('th_initial_creation'):
            for line in self:
                changes = []
                for fname in relevant_fields:
                    old_val = getattr(line, fname)
                    new_val = vals[fname]
                    if fname == 'th_lecturer_id':
                        old_str = old_val.name if old_val else 'Trống'
                        new_lec = self.env['th.lpm3.lecturer'].browse(new_val) if new_val else False
                        new_str = new_lec.name if new_lec else 'Trống'
                        if old_str != new_str:
                            changes.append(f"<b>Giảng viên:</b> {old_str} ➔ {new_str}")
                    elif fname == 'th_bank_id':
                        old_str = f"{old_val.acc_number} ({old_val.bank_id.name})" if old_val else 'Trống'
                        new_bank = self.env['res.partner.bank'].browse(new_val) if new_val else False
                        new_str = f"{new_bank.acc_number} ({new_bank.bank_id.name})" if new_bank else 'Trống'
                        if old_str != new_str:
                            changes.append(f"<b>Ngân hàng:</b> {old_str} ➔ {new_str}")
                    elif fname in ('th_contract_value', 'th_contract_limit'):
                        if old_val != new_val:
                            changes.append(f"<b>{fields_to_track[fname]}:</b> {old_val:,.0f} đ ➔ {new_val:,.0f} đ")
                    elif fname == 'th_note':
                        if (old_val or '') != (new_val or ''):
                            changes.append(f"<b>Ghi chú dòng:</b> {old_val or 'Trống'} ➔ {new_val or 'Trống'}")
                if changes:
                    tracked_changes[line.id] = (line.contract_id, line.th_lecturer_id.name or line.th_lecturer_name or 'Dòng GV', changes)

        res = super(ThLpm4ContractLine, self).write(vals)

        for line_id, (contract, lec_name, changes) in tracked_changes.items():
            if contract:
                body = f"<b>Cập nhật dòng Giảng viên [{lec_name}]:</b><br/>" + "<br/>".join(f"• {c}" for c in changes)
                contract.message_post(body=body, message_type='comment', subtype_xmlid='mail.mt_note')

        contracts = self.mapped('contract_id')
        if contracts:
            contracts._sync_lines_to_payments()
        return res

    def unlink(self):
        self._check_contract_lines_editable()
        lines_info = []
        contracts = self.mapped('contract_id')
        for line in self:
            if line.contract_id:
                lec_name = line.th_lecturer_id.name if line.th_lecturer_id else (line.th_lecturer_name or 'Chưa rõ')
                lines_info.append((line.contract_id, lec_name, line.th_contract_value, line.th_contract_limit))

        res = super(ThLpm4ContractLine, self).unlink()

        for contract, lec_name, val, limit in lines_info:
            body = f"<b>Đã xóa Giảng viên khỏi HĐ:</b> {lec_name} (Giá trị HĐ cũ: {val:,.0f} đ, Hạn mức cũ: {limit:,.0f} đ)"
            contract.message_post(body=body, message_type='comment', subtype_xmlid='mail.mt_note')
        if contracts:
            contracts._sync_lines_to_payments()
        return res
