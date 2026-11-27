from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MaintenanceStage(models.Model):
    _inherit = 'maintenance.stage'

    th_is_in_progress = fields.Boolean(string="Yêu cầu đang xử lý",
                                       help="Đánh dấu nếu trạng thái này đại diện cho việc đang tiến hành bảo trì/sửa chữa.")

    @api.constrains('th_is_in_progress', 'done')
    def th_check_stage_type_exclusivity(self):
        for rec in self:
            if rec.th_is_in_progress and rec.done:
                raise ValidationError(
                    "Trạng thái này không thể vừa là đang xử lý vừa là đã hoàn thành. Vui lòng chỉ chọn một trong hai đặc tính này.")
