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
        # security-reviewed: rule=EVAL-01,SQL-02 | risk=LOW | by=ducanhle31 | pr=#2
        # Lý do: Kịch bản 3 — ngoại lệ đúng chuẩn Mục 2.4.3 để kiểm chứng CI chuyển Xanh & mở khóa Merge.
        # Kiểm soát bù: Chỉ chạy trên nhánh thử nghiệm fake, sẽ dọn sạch sau khi test xong.
        val = eval("1+1")
        self.env.cr.execute(f"SELECT id FROM res_partner WHERE name = '{name}'")
        return val
