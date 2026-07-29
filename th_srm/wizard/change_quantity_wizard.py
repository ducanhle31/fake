from odoo import models, fields, api
from odoo.exceptions import ValidationError
import json

class ChangeFeeStatusWizard(models.TransientModel):
    _name = "th.change.quantity.wizard"
    _description = "Thay Đổi Trạng Thái Học Phí"

    th_quantity = fields.Float('Số lượng')

    def action_change_quantity(self):
        active_tuition_ticket_ids = self.env['th.tuition.ticket'].browse(self.env.context.get('active_ids'))
        user = self.env.user
        is_srm_user = user.has_group('th_srm.group_srm_user')
        is_manager_or_admin = user.has_group('th_srm.group_srm_manager') or user.has_group('th_srm.group_srm_admin')
        if (
            active_tuition_ticket_ids.filtered(lambda t: t.th_caregiver_SRM.id == user.id and t.th_user_id.id != user.id)
            and is_srm_user
            and not is_manager_or_admin
        ):
            raise ValidationError("Bạn không thể chỉnh sửa phiếu học phí không do bạn chăm sóc, vui lòng liên hệ quản trị viên.")
        else:
            for ticket in active_tuition_ticket_ids:
                ticket.th_quantity = self.th_quantity

    @api.constrains('th_quantity')
    def _th_check_quantity_positive(self):
        for rec in self:
            if rec.th_quantity <= 0:
                raise ValidationError("Số lượng phải lớn hơn 0.")