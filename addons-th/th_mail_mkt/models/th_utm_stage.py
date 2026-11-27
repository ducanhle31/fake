from odoo import fields, models

class UtmStage(models.Model):
    _inherit = 'utm.stage'

    th_is_stage_mail = fields.Boolean(
        string='Là trạng thái chiến dịch MKT',
        default=False,
        help="Đánh dấu nếu đây là trạng thái hợp lệ để sử dụng trong các chiến dịch Marketing Email."
    )
