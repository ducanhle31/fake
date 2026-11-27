from odoo import fields, models


class MktProjectTaskStage(models.Model):
    _name = "th.mkt.project.task.type"
    _description = "Mkt project task type"
    _order = "sequence, id"

    sequence = fields.Integer(default=50, string="Trình tự")
    name = fields.Char(required=True, translate=True, string="Tên giai đoạn")
    fold = fields.Boolean(
        "Folded in Kanban",
        help="If enabled, this stage will be displayed as folded in the Kanban view of your projects. Projects in a folded stage are considered as closed.",
    )
    th_mkt_project_task_ids = fields.One2many(
        comodel_name="th.mkt.project.task",
        inverse_name="th_mkt_project_task_type_id",
        string="Nhiệm vụ",
    )
    th_is_send_email = fields.Boolean(string="Gửi email", store=True, default=False)
    th_is_manager_only_stage = fields.Boolean(string="Chỉ quản lý được phép chuyển", store=True, default=False)
