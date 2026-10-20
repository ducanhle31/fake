# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ThRejectCccdWizard(models.TransientModel):
    _name = 'th.reject.cccd.wizard'
    _description = 'Wizard Lý do từ chối xác thực CCCD'

    partner_id = fields.Many2one('res.partner', string='Khách hàng', required=True)
    reason = fields.Text(string='Lý do từ chối', required=True)

    def action_confirm_reject(self):
        self.ensure_one()
        if not self.reason or not self.reason.strip():
            raise ValidationError(_("Vui lòng nhập lý do từ chối đối chiếu CCCD!"))

        clean_reason = self.reason.strip()
        self.partner_id.write({
            'th_cccd_status': 'rejected',
            'th_cccd_reject_reason': clean_reason,
        })
        self.partner_id.th_send_cccd_webhook('rejected', clean_reason)
        return {'type': 'ir.actions.act_window_close'}