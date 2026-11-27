from odoo import models, fields

class StudentCare(models.Model):
    _inherit = "th.student"

    def write(self, vals):
        res = super(StudentCare, self).write(vals)

        # Những trường trực tiếp trên th.student cần đồng bộ
        fields_to_sync = {
            'th_student_code',
            'th_class',
            'th_origin_id',
            'th_major_id',
            # Bắt thêm: khi đổi partner (tên sv), ngành, kỳ
            'th_partner_id',
            'th_semester',
            'th_specialization_class',
        }

        if not fields_to_sync.intersection(vals.keys()):
            return res

        # Tìm những phiếu đã đồng bộ của sv này
        tickets = self.env['th.tuition.ticket'].search([
            ('th_partner_id', 'in', self.ids),
            ('th_is_sync_b2c', '=', True)
        ])
        # Cập nhật đồng bộ phiếu
        for ticket in tickets:
            data = ticket._prepare_b2c_data()
            ticket.update_ticket_b2c(data)

        return res
