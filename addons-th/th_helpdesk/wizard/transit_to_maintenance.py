from odoo import models, fields, api
from odoo.exceptions import UserError


class TransitToMaintenanceWizard(models.TransientModel):
    _name = 'th.maintenance.wizard'
    _description = 'Wizard Chuyển Sang Sửa Chữa'

    th_request_id = fields.Many2one('helpdesk.ticket', string="Yêu cầu")
    th_equipment_id = fields.Many2one('maintenance.equipment', string="Thiết bị sửa chữa", required=True)
    th_equipment_domain = fields.Many2many('maintenance.equipment', compute="_compute_equipment_domain")
    th_employee_id = fields.Many2one('hr.employee', string="Nhân viên")

    @api.depends('th_equipment_id')
    def _compute_equipment_domain(self):
        for record in self:
            if record.th_request_id and record.th_request_id.partner_id:
                user_employee_id = self.env['res.users'].search([('partner_id', '=', record.th_request_id.partner_id.id)], limit=1)
                hr_employee_id = self.env['hr.employee'].search([('user_id', '=', user_employee_id.id)], limit=1)
                if not hr_employee_id:
                    raise UserError("Khách hàng không có sản phẩm")
                record.th_employee_id = hr_employee_id.id
                record.th_equipment_domain = self.env['maintenance.equipment'].search([
                    ('employee_id', '=', hr_employee_id.id)
                ])
            else:
                record.th_equipment_domain = False

    def confirm_change(self):
        request = self.env['helpdesk.ticket'].browse(self.th_request_id.id)
        fix_request = self.env['th.fix.request'].create({
            'name': request.name,
            'th_employee_id': self.th_employee_id.id,
            'th_estimated_deadline': request.th_deadline_user,
            'th_attachment_ids': [(6, 0, request.th_attachment_ids.ids)],
            'th_priority': request.priority,
            'th_reason': request.description,
            'th_equipment': self.th_equipment_id.id
        })
        request.write({
            'th_requests_id': fix_request.id
        })
        request.message_post(
            body=f"Yêu cầu sửa chữa đã được tạo: <b>{fix_request.name}</b>",
            subtype_xmlid="mail.mt_note"
        )


