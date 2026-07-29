from odoo import models, fields, api
import json
from odoo.exceptions import ValidationError

class ChangeFeeStatusWizard(models.TransientModel):
    _name = "th.change.fee.status.wizard"
    _description = "Thay Đổi Trạng Thái Học Phí"

    th_fee_status = fields.Selection([('undone', 'Chưa hoàn thành'), ('done', 'Hoàn thành')],
                                     string='Trạng Thái Học Phí', readonly=False, tracking=True, store=True)
    th_fee_status_particular_id = fields.Many2one('th.fee.status.particular', string="Trạng thái học phí chi tiết",
                                                  tracking=True, readonly=False)
    th_domain_fee_status_particular_tuition = fields.Char(compute="fee_status_detail_particular_domain")

    def action_change_fee_status(self):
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
        for ticket in active_tuition_ticket_ids:
            ticket.th_fee_status = self.th_fee_status
            ticket.th_fee_status_particular_id = self.th_fee_status_particular_id.id

    @api.depends('th_fee_status')
    def fee_status_detail_particular_domain(self):
        for rec in self:
            domain = []
            if rec.th_fee_status:
                fee_status_particular = self.env['th.fee.status.particular'].search(
                    [('th_fee_status', '=', rec.th_fee_status)]).ids
                domain.append(('id', 'in', fee_status_particular))
            rec.th_domain_fee_status_particular_tuition = json.dumps(domain)