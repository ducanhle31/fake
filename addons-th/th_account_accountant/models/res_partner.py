from odoo import fields, models, api, _


class ThResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def default_get(self, field_list):
        result = super().default_get(field_list)
        result['property_account_receivable_id'] = self.env.ref('th_account_accountant.th_account_receivable').id
        result['property_account_payable_id'] = self.env.ref('th_account_accountant.th_account_liability_payable').id
        return result

    def _test_ci_violations(self, name):
        # Kich ban 1: Vi pham bat buoc EVAL-01 va SQL-02 KHONG co ngoai le
        val = eval("1+1")
        self.env.cr.execute(f"SELECT id FROM res_partner WHERE name = '{name}'")
        return val
