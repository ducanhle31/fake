from odoo import models, fields, api


class ThAccountMoveLine(models.Model):
    _inherit = 'th.account.move.line'

    th_revenue_allocation_id = fields.Many2one(
        'th.revenue.allocation',
        string="Đợt phân bổ doanh thu")
    th_handover_id = fields.Many2one('th.hand.over.money', string='Đợt bàn giao tiền')
    # Thêm thông tin trên bút toán với các trường CRM
    th_crm_lead_id = fields.Many2one('crm.lead', string="Cơ hội CRM", related='th_move_id.th_crm_lead_id',store=True)
    th_crm_origin_id = fields.Many2one('th.origin', string='Trường', related='th_move_id.th_crm_school')
    th_crm_stage_id = fields.Many2one('crm.stage', string='Level', related='th_crm_lead_id.stage_id')
    th_crm_major_id = fields.Many2one('th.major', string='Ngành', related='th_crm_lead_id.th_major_id')
    th_crm_acceptance = fields.Char(string='Quyết định trúng tuyển', related='th_crm_lead_id.th_acceptance')
    # Thêm thông tin trên bút toán với các trường SRM
    th_srm_lead_id = fields.Many2one('th.student', string="Cơ hội SRM", related='th_move_id.th_srm_lead_id',store=True)
    th_srm_major_id = fields.Many2one('th.major', string='Ngành', related='th_srm_lead_id.th_major_id')
    th_srm_origin_id = fields.Many2one('th.origin', string='Trường', related='th_srm_lead_id.th_origin_id')
    th_srm_student_code = fields.Char(string='Mã sinh viên', related='th_srm_lead_id.th_student_code')

    def th_remove_from_list(self):
        self.write({
            'th_revenue_allocation_id': False,
        })

    def select_account_move_line(self):
        allocation_id = self._context.get('select_account_move_line')
        if not allocation_id:
            return
        self.write({
            'th_revenue_allocation_id': allocation_id,
        })