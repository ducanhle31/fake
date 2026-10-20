from odoo import api, fields, models, _

class ThLpm3ApprovalConfirmWizard(models.TransientModel):
    _name = 'th.lpm3.approval.confirm.wizard'
    _description = 'Xác nhận duyệt lại Contact'

    th_request_id = fields.Many2one('th.lpm3.warehouse.request', required=True, readonly=True)
    
    def action_confirm(self):
        self.ensure_one()
        return self.th_request_id.with_context(confirm_repeated_approval=True).action_approve()
