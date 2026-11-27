from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

class ThMktTaskChannel(models.Model):
    _name = "th.mkt.task.channel"
    _description = "Mkt task channel"

    th_project_task_id = fields.Many2one(comodel_name="th.mkt.project.task", string="Nhiệm vụ")
    th_channel_id = fields.Many2one(comodel_name="th.info.channel", string="Kênh triển khai")
    th_l0 = fields.Integer(string="Chỉ tiêu L0", default=0, store=True)
    th_l2 = fields.Integer(string="Chỉ tiêu L2", default=0, store=True)
    th_new_l5b = fields.Integer(string="Chỉ tiêu L5B mới", default=0, store=True)
    th_cumulative_l5b = fields.Integer(string="Chỉ tiêu L5B lũy kế", default=0, store=True)
    th_total_l5b = fields.Integer(string="Chỉ tiêu L5B tổng", default=0, store=True, compute="_compute_th_total_l5b")
    th_l8 = fields.Integer(string="Chỉ tiêu L8", default=0, store=True)
    th_budget_plan = fields.Float(string="Ngân sách", default=0, store=True)

    # Hàm tính chỉ tiêu L5B tổng = chỉ tiêu L5B mới + chỉ tiêu L5B lũy kế
    @api.depends("th_new_l5b", "th_cumulative_l5b")
    def _compute_th_total_l5b(self):
        for rec in self:
            rec.th_total_l5b = rec.th_new_l5b + rec.th_cumulative_l5b

    @api.constrains(
        "th_l0",
        "th_l2",
        "th_new_l5b",
        "th_cumulative_l5b",
        "th_l8",
        "th_budget_plan",
    )
    def _check_non_negative_numeric_fields(self):
        field_labels = {
            "th_l0": self._fields["th_l0"].string,
            "th_l2": self._fields["th_l2"].string,
            "th_new_l5b": self._fields["th_new_l5b"].string,
            "th_cumulative_l5b": self._fields["th_cumulative_l5b"].string,
            "th_l8": self._fields["th_l8"].string,
            "th_budget_plan": self._fields["th_budget_plan"].string,
        }
        for rec in self:
            for field_name, label in field_labels.items():
                if rec[field_name] < 0:
                    raise ValidationError(_("Trường '%s' không được nhập số âm.") % label)

    # Lọc kênh theo project
    @api.onchange("th_channel_id")
    def _onchange_th_channel(self):
        for rec in self:
            th_project_task = rec.th_project_task_id
            th_project = th_project_task.th_mkt_project_id if th_project_task else False
            if th_project:
                return {
                    "domain":{
                        "th_channel_id" : [("id", "in", th_project.th_mkt_channel_ids.ids)]
                    }
                }
            else:
                return {
                    "domain":{
                        "th_channel_id" : []
                    }
                }
