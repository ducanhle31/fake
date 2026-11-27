from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MktTargetExpense(models.Model):
    _name = "th.mkt.target.expense"
    _description = "Mkt target expense"

    th_project_task_id = fields.Many2one(
        comodel_name="th.mkt.project.task", string="Nhiệm vụ", store=True
    )
    th_channel_id = fields.Many2one("th.info.channel", "Kênh", required=True)
    th_expense_date = fields.Date(string="Thời gian", store=True)
    th_user_ids = fields.Many2many(
        comodel_name="res.users",
        string="Nhân sự",
        required=True,
    )
    th_expense_cost = fields.Float(string="Chi phí chi tiêu", store=True, default=0.0)
    th_expense_note = fields.Text(string="Ghi chú", store=True)
    th_expense_type = fields.Selection(
        [
            ("l0", "L0"),
            ("l2", "L2"),
            ("l5b_new", "L5B mới"),
            ("l5b_cum", "L5B lũy kế"),
            ("l8", "L8"),
        ],
        string="Loại chi tiêu",
        required=True,
    )

    @api.constrains("th_expense_cost")
    def _check_non_negative_expense_cost(self):
        for rec in self:
            if rec.th_expense_cost < 0:
                raise ValidationError(
                    _("Trường '%s' không được nhập số âm.") % self._fields["th_expense_cost"].string
                )
