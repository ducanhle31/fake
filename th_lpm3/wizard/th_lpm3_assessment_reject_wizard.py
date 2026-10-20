from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class ThLpm3AssessmentRejectWizard(models.TransientModel):
    _name = 'th.lpm3.assessment.reject.wizard'
    _description = 'Wizard từ chối thẩm định'

    th_assessment_id = fields.Many2one('th.lpm3.assessment', required=True)
    th_note = fields.Text(string='Nhận xét', required=True)

    def action_confirm_reject(self):
        self.ensure_one()
        if not self.th_note:
            raise ValidationError(_('Vui lòng nhập nhận xét khi từ chối thẩm định'))
            
        user = self.env.user
        assessment = self.th_assessment_id
        if assessment.th_state_code == 'g3':
            assessment.th_note_l1 = f"{assessment.th_note_l1 or ''}\n[{user.name}]: {self.th_note}"
        elif assessment.th_state_code == 'g4':
            assessment.th_note_l2 = f"{assessment.th_note_l2 or ''}\n[{user.name}]: {self.th_note}"
        elif assessment.th_state_code == 'g5':
            assessment.th_note_l3 = f"{assessment.th_note_l3 or ''}\n[{user.name}]: {self.th_note}"
        elif assessment.th_state_code == 'g6':
            assessment.th_note_l4 = f"{assessment.th_note_l4 or ''}\n[{user.name}]: {self.th_note}"
            
        assessment.write({
            'result': 'failed'
        })
        return {'type': 'ir.actions.act_window_close'}
