import json
from odoo.tools.safe_eval import safe_eval
from odoo import models, fields, api


class ThPayslipComplaintWizard(models.TransientModel):
    _name = 'th.payslip.complaint.wizard'
    _description = 'Wizard Khiếu nại Phiếu lương'

    th_payslip_id = fields.Many2one('hr.payslip')
    th_complaint_reason = fields.Text(string='Lý do khiếu nại')
    th_complaint_handler_id = fields.Many2one('res.users', string='Người xử lý')
    th_complaint_handler_domain = fields.Char(string='Doamin lấy người xử lý khiếu nại', compute='_compute_th_complaint_handler_id')

    @api.depends('th_complaint_handler_id')
    def _compute_th_complaint_handler_id(self):
        for record in self:
            if record.th_payslip_id:
                param = self.env['ir.config_parameter'].sudo().get_param('th_complaint_handler_ids') or "[]"
                handler_ids = safe_eval(param)
                record.th_complaint_handler_domain = json.dumps([('id', 'in', handler_ids)])
            else:
                record.th_complaint_handler_domain = json.dumps([])

    def action_confirm(self):
        self.ensure_one()
        self.th_payslip_id.sudo().write({
            'th_complaint_date': fields.Date.today(),
            'th_complaint_reason': self.th_complaint_reason,
            'th_complaint_handler_id': self.th_complaint_handler_id,
            'th_complaint_status': 'new',
            'th_complaint_response': '',
        })

        return {'type': 'ir.actions.act_window_close'}

class ThPayslipComplaintConfirmWizard(models.TransientModel):
    _name = 'th.payslip.complaint.confirm.wizard'
    _description = 'Wizard Xác nhận Hoàn thành Xử lý Khiếu nại'

    th_payslip_id = fields.Many2one('hr.payslip', string='Phiếu lương', required=True, readonly=True)
    th_new_status = fields.Selection([
        ('resolved', 'Đã giải quyết'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái mới', required=True, readonly=True)
    th_complaint_response = fields.Text(string='Phản hồi của kế toán')
    
    def action_confirm(self):
        """Xác nhận hoàn thành xử lý khiếu nại và ghi vào chatter"""
        self.ensure_one()

        payload = {
            'th_complaint_status': self.th_new_status,
            'th_complaint_response': self.th_complaint_response,
        }

        self.th_payslip_id.with_context(skip_complaint_confirm_dialog=True).write(payload)
        return {'type': 'ir.actions.act_window_close'}
    
    def action_cancel(self):
        """Hủy thao tác"""
        return {'type': 'ir.actions.act_window_close'}
