from odoo import models, fields
from odoo.exceptions import ValidationError

class ThAccountStatementSelectModule(models.TransientModel):
    _name = "th.account.statement.split"
    _description = "Chia sao kê hàng loạt"

    th_module_id = fields.Selection(selection=[('crm', 'CRM'), ('apm', 'APM'), ('srm', 'SRM')],string="Module", default= False, tracking=True)

    def action_split_account_statement(self):
        self.ensure_one()
        account_statements = self.env["th.account.statement"].sudo().search([("id", "in", self.env.context.get("active_ids"))])
        if any(a.th_module_id for a in account_statements):
            raise ValidationError(f"Không thể chia cho Module {self.th_module_id} vì danh sách bản ghi bạn chọn đã có ít nhất 1 bản sao kê đã được đánh dấu Module!\n(Hãy chọn các bản ghi chưa đánh dấu với Module nào bằng cách dùng Bộ lọc.)")
        
        # Chia module cho danh sách sao kê đã chọn
        account_statements.write({
            "th_module_id": self.th_module_id
        })
