from odoo import api, fields, models, _
from ast import literal_eval


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    def _domain_th_l_a_manager_ids(self):
        res = super()._domain_th_l_a_manager_ids()
        if len(res) > 0:
            user_ids = self.env['res.users'].browse(res[0][2]).filtered(lambda u: u.has_group('hr_holidays.group_hr_holidays_manager'))
        else:
            user_ids = self.env['res.users'].search([]).filtered(lambda u: u.has_group('hr_holidays.group_hr_holidays_manager'))
        return [('id', 'in', user_ids.ids)]

    th_l_a_manager_ids = fields.Many2many(domain=_domain_th_l_a_manager_ids)
