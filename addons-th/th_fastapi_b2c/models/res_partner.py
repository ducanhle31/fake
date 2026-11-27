import logging
from odoo import models

_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = "res.partner"

    def write(self, vals):
        res = super(ResPartner, self).write(vals)

        # Chỉ xử lý khi tên sinh viên (name) thay đổi — đây là trường
        # duy nhất trên res.partner ảnh hưởng đến dữ liệu B2C của phiếu học phí
        # (th_student_name là related không-store từ th_partner_id.name)
        if 'name' not in vals:
            return res

        try:
            TuitionTicket = self.env['th.tuition.ticket']
            # Tìm th.student liên kết với các partner vừa đổi tên
            students = self.env['th.student'].search([
                ('th_partner_id', 'in', self.ids),
            ])
            if not students:
                return res

            # Tìm phiếu học phí đã đồng bộ B2C của các sinh viên này
            tickets = TuitionTicket.search([
                ('th_partner_id', 'in', students.ids),
                ('th_is_sync_b2c', '=', True),
            ])
            for ticket in tickets:
                data = ticket._prepare_b2c_data()
                ticket.update_ticket_b2c(data)
        except Exception as e:
            _logger.error(
                "[B2C Sync] Lỗi khi đồng bộ phiếu học phí sau khi đổi tên partner %s: %s",
                self.ids, str(e)
            )

        return res
