from odoo import models, fields, api

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_required_approver_ids = fields.Many2many('res.users', relation="th_admin_zns", string="Người phê duyệt mẫu và chiến dịch")

    def set_values(self):
        super().set_values()
        self.env['ir.config_parameter'].set_param(
            'th_required_approver_ids',
            self.th_required_approver_ids.ids
        )

    @api.model
    def get_values(self):
        res = super().get_values()
        approver_ids = self.env['ir.config_parameter'].sudo().get_param(
            'th_required_approver_ids', default="[]"
        )
        res.update({
            'th_required_approver_ids': [(6, 0, eval(approver_ids))] if approver_ids else []
        })
        return res
