from odoo import models, fields, api
from odoo.exceptions import UserError


class TransitToMaintenanceWizard(models.TransientModel):
    _name = 'th.maintenance.wizard'
    _description = 'Wizard Chuyển Sang Sửa Chữa'

    # Ticket từ CE (th.helpdesk.ticket)
    th_ce_request_id = fields.Many2one(
        'th.helpdesk.ticket',
        string="Yêu cầu hỗ trợ",
        ondelete='set null',
    )

    th_equipment_id = fields.Many2one('maintenance.equipment', string="Thiết bị sửa chữa", required=True)
    th_equipment_domain = fields.Many2many('maintenance.equipment', compute="_compute_equipment_domain")
    th_employee_id = fields.Many2one('hr.employee', string="Nhân viên")
    th_user_id = fields.Many2one('res.users', string='Phân công cho', required=True)

    def _get_ticket_partner(self):
        """Lấy partner từ ticket CE. Có thể được override bởi module Enterprise."""
        self.ensure_one()
        if self.th_ce_request_id:
            return self.th_ce_request_id.th_partner_id
        return False

    @api.depends('th_ce_request_id')
    def _compute_equipment_domain(self):
        for record in self:
            partner = record._get_ticket_partner()
            if partner:
                user_employee_id = self.env['res.users'].search(
                    [('partner_id', '=', partner.id)], limit=1
                )
                hr_employee_id = self.env['hr.employee'].search(
                    [('user_id', '=', user_employee_id.id)], limit=1
                )
                if hr_employee_id:
                    record.th_employee_id = hr_employee_id.id
                    record.th_equipment_domain = self.env['maintenance.equipment'].search([
                        ('employee_id', '=', hr_employee_id.id)
                    ])
                else:
                    record.th_equipment_domain = False
            else:
                record.th_equipment_domain = False

    def _check_permission(self):
        """Kiểm tra quyền hạn. Có thể được override bởi module Enterprise."""
        if self.th_user_id and self.th_user_id == self.env.user:
            return True
        if self.user_has_groups('th_helpdesk_ce.th_helpdesk_group_care_team'):
            return True
        return False

    def _create_fix_request(self, name, partner_id, deadline, attachment_ids, priority, reason):
        """Tạo phiếu sửa chữa."""
        return self.env['th.fix.request'].create({
            'name': name,
            'th_employee_id': self.th_employee_id.id,
            'th_estimated_deadline': deadline,
            'th_attachment_ids': [(6, 0, attachment_ids)] if attachment_ids else [],
            'th_priority': priority,
            'th_reason': reason,
            'th_equipment': self.th_equipment_id.id,
            'th_user_id': self.th_user_id.id,
        })

    def confirm_change(self):
        if not self._check_permission():
            raise UserError("Không có quyền thêm yêu cầu sửa chữa")

        # Xử lý ticket CE
        if self.th_ce_request_id:
            request = self.th_ce_request_id
            if request.th_requests_id:
                raise UserError("Yêu cầu sửa chữa đã tạo")
            fix_request = self._create_fix_request(
                name=request.name,
                partner_id=request.th_partner_id.id,
                deadline=request.th_deadline_user,
                attachment_ids=request.th_attachment_ids.ids,
                priority=request.th_priority,
                reason=request.th_description,
            )
            request.write({'th_requests_id': fix_request.id})
            request.message_post(
                body=f"Yêu cầu sửa chữa đã được tạo: <b>{fix_request.name}</b>",
                subtype_xmlid="mail.mt_note"
            )
        else:
            raise UserError("Không tìm thấy phiếu hỗ trợ")
