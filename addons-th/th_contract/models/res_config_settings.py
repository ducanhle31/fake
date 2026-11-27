from odoo import api, fields, models, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_contract_reminder_delay = fields.Integer(string='Trì hoãn nhắc nhở hết hạn hợp đồng')

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        params = self.env['ir.config_parameter'].sudo()
        th_contract_reminder_delay = params.get_param('th_contract_reminder_delay', default=False)
        res.update(th_contract_reminder_delay=th_contract_reminder_delay)
        return res

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('th_contract_reminder_delay', self.th_contract_reminder_delay)
