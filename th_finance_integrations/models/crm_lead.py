from odoo import models, fields, api


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    def select_revenue_list(self):
        active_ids = self.env['crm.lead'].browse(self._context.get('active_ids'))
        th_account_move_line_ids = self.env['th.account.move.line'].sudo().search(
            [('th_crm_lead_id', 'in', active_ids.ids), ('th_revenue_allocation_id', '=', False),('th_credit', '!=', 0)])
        if th_account_move_line_ids:
            th_account_move_line_ids.write({
            'th_revenue_allocation_id': self._context.get('select_revenue_list', False),
        })


