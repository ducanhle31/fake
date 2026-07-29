from odoo import models, fields, api, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_approver_ids = fields.Many2many("res.users",
                                       "th_payroll_approver_rel", default = False,
                                       string="Người phê duyệt")
    th_complaint_handler_ids = fields.Many2many("res.users",
                                                "th_payroll_complaint_handler_rel",
                                                string="Người xử lý khiếu nại")

    def set_values(self):
        super().set_values()
        self.env['ir.config_parameter'].set_param('th_approver_ids', self.th_approver_ids.ids)
        self.env['ir.config_parameter'].set_param('th_complaint_handler_ids', self.th_complaint_handler_ids.ids)

    @api.model
    def get_values(self):
        res = super().get_values()
        th_approver_ids = self.env['ir.config_parameter'].sudo().get_param('th_approver_ids')
        th_complaint_handler_ids = self.env['ir.config_parameter'].sudo().get_param('th_complaint_handler_ids')
        if th_approver_ids or th_complaint_handler_ids:
            res.update(th_approver_ids=[(6, 0, eval(th_approver_ids))],
                       th_complaint_handler_ids=[(6, 0, eval(th_complaint_handler_ids))])
        return res
