from odoo import fields, models

class MktProjectStage(models.Model):
    _name = 'th.mkt.project.stage'
    _description = 'Mkt project Stage'
    _order = 'sequence, id'

    sequence = fields.Integer(default=50, string="Trình tự")
    name = fields.Char(required=True, translate=True, string="Tên giai đoạn")
    fold = fields.Boolean('Folded in Kanban',
        help="If enabled, this stage will be displayed as folded in the Kanban view of your projects. Projects in a folded stage are considered as closed.")
    th_mkt_project_ids = fields.One2many(comodel_name="th.mkt.project", inverse_name="th_mkt_project_stage_id", string="Dự án")
