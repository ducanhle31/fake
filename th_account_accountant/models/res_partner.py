from odoo import fields, models, api, _


class ThResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def default_get(self, field_list):
        result = super().default_get(field_list)
        result['property_account_receivable_id'] = self.env.ref('th_account_accountant.th_account_receivable').id
        result['property_account_payable_id'] = self.env.ref('th_account_accountant.th_account_liability_payable').id
        return result
