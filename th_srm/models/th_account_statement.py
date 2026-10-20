# -*- coding: utf-8 -*-
import re
from odoo import models, api, fields

class ThAccountStatement(models.Model):
    _inherit = "th.account.statement"

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThAccountStatement, self).create(vals_list)
        if not hasattr(super(ThAccountStatement, self), '_link_invoice'):
            for rec in records:
                rec._link_invoice()
        return records

    def write(self, vals):
        res = super(ThAccountStatement, self).write(vals)
        # Tự động chạy đối soát khi đổi nội dung nếu th_finance_integrations chưa được cài đặt
        if not hasattr(super(ThAccountStatement, self), '_link_invoice'):
            for rec in self:
                if 'th_description' in vals:
                    rec._link_invoice()
        return res

    def _link_invoice(self):
        has_super_link = hasattr(super(ThAccountStatement, self), '_link_invoice')
        if has_super_link:
            # Chạy logic liên kết hóa đơn mặc định của th_finance_integrations trước
            super(ThAccountStatement, self)._link_invoice()
        else:
            self.write({
                'th_account_invoice_ids': [(5, 0, 0)],
                'th_state_link_invoice': False,
                'th_link_status': False,
            })
        
        # Nếu chưa tìm thấy hóa đơn nào
        if not self.th_account_invoice_ids:
            desc = self.th_description or ''
            tokens = []
            for token in re.split(r'[^a-zA-Z0-9]', desc):
                cleaned = token.strip()
                if len(cleaned) >= 4:
                    tokens.append(cleaned)
                    tokens.append(cleaned.upper())
                    tokens.append(cleaned.lower())
            
            if tokens and self.th_account_journal_id:
                domain = [
                    ('move_type', '=', 'out_invoice'),
                    ('state', '=', 'posted'),
                    ('payment_state', 'in', ('not_paid', 'partial')),
                    ('th_account_move', '=', 'srm'),
                    ('company_id', '=', self.th_account_journal_id.company_id.id),
                    '|',
                    ('th_student_code', 'in', tokens),
                    ('th_identifier_code', 'in', tokens)
                ]
                matching_invoices = self.env['account.move'].search(domain)
                
                if len(matching_invoices) == 1:
                    # Gán hóa đơn vào sao kê và tự cập nhật các trạng thái liên kết
                    self.write({
                        'th_account_invoice_ids': [(6, 0, matching_invoices.ids)],
                        'th_state_link_invoice': 'success',
                        'th_link_status': False,
                        'state': 'confirmed',
                    })
