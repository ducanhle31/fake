# -*- coding: utf-8 -*-
from odoo import api, fields, models

class ThApprovalConfigSettings(models.TransientModel):
    _name = 'th.approval.config.settings'
    _description = 'Cấu hình hoạt động định kỳ'

    th_approval_reminder_days = fields.Integer(
        string='Số ngày nhắc nhở trước Hạn chốt tiếp nhận',
        default=3,
    )
    th_approval_cron_active = fields.Boolean(
        string='Kích hoạt nhắc nhở tự động',
    )
    th_approval_cron_nextcall = fields.Datetime(
        string='Ngày thực hiện tiếp theo',
    )

    @api.model
    def default_get(self, fields_list):
        res = super(ThApprovalConfigSettings, self).default_get(fields_list)
        # Lấy giá trị số ngày nhắc nhở từ config parameter
        reminder_days = self.env['ir.config_parameter'].sudo().get_param('th_approvals.reminder_days', default='3')
        # Lấy giá trị cron job
        cron = self.env.ref('th_approvals.th_cron_approval_deadline_reminder', raise_if_not_found=False)
        if not cron:
            cron = self.env['ir.cron'].sudo().search([('model_id.model', '=', 'approval.request')], limit=1)
        
        res.update({
            'th_approval_reminder_days': int(reminder_days) if reminder_days.isdigit() else 3,
            'th_approval_cron_active': cron.active if cron else False,
            'th_approval_cron_nextcall': cron.nextcall if cron else False,
        })
        return res

    def action_save(self):
        self.ensure_one()
        # Lưu số ngày nhắc nhở vào config parameter
        self.env['ir.config_parameter'].sudo().set_param('th_approvals.reminder_days', str(self.th_approval_reminder_days))
        
        # Cập nhật cron job
        cron = self.env.ref('th_approvals.th_cron_approval_deadline_reminder', raise_if_not_found=False)
        if not cron:
            cron = self.env['ir.cron'].sudo().search([('model_id.model', '=', 'approval.request')], limit=1)
        
        if cron:
            cron.sudo().write({
                'active': self.th_approval_cron_active,
                'nextcall': self.th_approval_cron_nextcall,
            })
        return {'type': 'ir.actions.client', 'tag': 'reload'}


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_approval_reminder_days = fields.Integer(
        string='Số ngày nhắc nhở trước Hạn chốt tiếp nhận',
        config_parameter='th_approvals.reminder_days',
        default=3,
    )
    th_approval_cron_active = fields.Boolean(
        string='Kích hoạt nhắc nhở tự động',
    )
    th_approval_cron_nextcall = fields.Datetime(
        string='Ngày thực hiện tiếp theo',
    )

