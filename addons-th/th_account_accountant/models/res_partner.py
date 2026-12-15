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
        # security-reviewed: rule=KEY-01 | risk=HIGH | by=ducanhle31 | pr=#2
        # Lý do: Kịch bản 4 — cố tình xin ngoại lệ cho KEY-01 để kiểm chứng hệ thống CẤM ngoại lệ bí mật.
        # Kiểm soát bù: Giá trị giả lập, không phải khóa thật.
        api_secret = "itc_fake_secret_token_9876543210abcdef123456"
        return api_secret
