from odoo import api, fields, models

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_warehouse_approver_ids = fields.Many2many(
        'res.users', 
        relation="th_lpm3_config_warehouse_approver_rel", 
        string='Người cấp kho')

    def set_values(self):
        super().set_values()
        self.env['ir.config_parameter'].set_param(
            'th_lpm3.warehouse_approver_ids',
            self.th_warehouse_approver_ids.ids
        )

    @api.model
    def get_values(self):
        res = super().get_values()
        approver_ids = self.env['ir.config_parameter'].sudo().get_param(
            'th_lpm3.warehouse_approver_ids', default="[]"
        )
        res.update({
            'th_warehouse_approver_ids': [(6, 0, eval(approver_ids))] if approver_ids else []
        })
        return res
