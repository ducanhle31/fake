from odoo import models, fields, api
from odoo.exceptions import UserError


class TransitToMaintenanceWizardEnterprise(models.TransientModel):
    """Mở rộng th.maintenance.wizard để hỗ trợ helpdesk.ticket (Odoo Enterprise).
    
    Class này được load khi module th_helpdesk_maintenance được cài cùng với 
    module helpdesk (Enterprise). Nó thêm field th_request_id cho Enterprise ticket
    và override các method để xử lý cả hai loại ticket.
    """
    _inherit = 'th.maintenance.wizard'

    th_request_id = fields.Many2one(
        'helpdesk.ticket',
        string="Yêu cầu hỗ trợ (Enterprise)",
        ondelete='set null',
    )

    def _get_ticket_partner(self):
        """Override để hỗ trợ cả Enterprise và CE."""
        self.ensure_one()
        if self.th_ce_request_id:
            return self.th_ce_request_id.th_partner_id
        if self.th_request_id:
            return self.th_request_id.partner_id
        return False

    @api.depends('th_request_id', 'th_ce_request_id')
    def _compute_equipment_domain(self):
        """Override để thêm dependency vào th_request_id."""
        return super()._compute_equipment_domain()

    def _check_permission(self):
        """Override để thêm check group Enterprise."""
        if super()._check_permission():
            return True
        # Thêm check group Enterprise
        try:
            if self.user_has_groups('th_helpdesk_ce.th_helpdesk_group_care_team'):
                return True
        except Exception:
            pass
        return False

    def confirm_change(self):
        if not self._check_permission():
            raise UserError("Không có quyền thêm yêu cầu sửa chữa")

        # Xử lý ticket Enterprise
        if self.th_request_id:
            request = self.th_request_id
            if request.th_requests_id:
                raise UserError("Yêu cầu sửa chữa đã tạo")
            fix_request = self._create_fix_request(
                name=request.name,
                partner_id=request.partner_id.id,
                deadline=request.th_deadline_user,
                attachment_ids=request.th_attachment_ids.ids,
                priority=request.priority,
                reason=request.description,
            )
            request.write({'th_requests_id': fix_request.id})
            request.message_post(
                body=f"Yêu cầu sửa chữa đã được tạo: <b>{fix_request.name}</b>",
                subtype_xmlid="mail.mt_note"
            )
        # Xử lý ticket CE
        elif self.th_ce_request_id:
            return super().confirm_change()
        else:
            raise UserError("Không tìm thấy phiếu hỗ trợ")
