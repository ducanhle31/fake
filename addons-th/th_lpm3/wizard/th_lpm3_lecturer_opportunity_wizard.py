from odoo import api, fields, models

class ThLpm3LecturerOpportunityWizard(models.TransientModel):
    _name = 'th.lpm3.lecturer.opportunity.wizard'
    _description = 'Danh sách cơ hội của Giảng viên'

    th_lecturer_id = fields.Many2one('th.lpm3.lecturer', string='Giảng viên', required=True)
    th_long_opportunity_ids = fields.One2many('th.lpm3.lecturer.long.opp.wizard.line', 'th_wizard_id', string='Cơ hội dài hạn')
    th_short_opportunity_ids = fields.One2many('th.lpm3.lecturer.short.opp.wizard.line', 'th_wizard_id', string='Cơ hội ngắn hạn')

class ThLpm3LecturerLongOppWizardLine(models.TransientModel):
    _name = 'th.lpm3.lecturer.long.opp.wizard.line'
    _description = 'Dòng cơ hội dài hạn (Wizard)'

    th_wizard_id = fields.Many2one('th.lpm3.lecturer.opportunity.wizard', required=True, ondelete='cascade')
    th_origin_name = fields.Char(string='Trường')
    th_course_name = fields.Char(string='Tên học phần')
    th_level_name = fields.Char(string='Level')

class ThLpm3LecturerShortOppWizardLine(models.TransientModel):
    _name = 'th.lpm3.lecturer.short.opp.wizard.line'
    _description = 'Dòng cơ hội ngắn hạn (Wizard)'

    th_wizard_id = fields.Many2one('th.lpm3.lecturer.opportunity.wizard', required=True, ondelete='cascade')
    th_solution_line_name = fields.Char(string='Dòng giải pháp')
    th_subject_name = fields.Char(string='Bộ môn')
    th_level_name = fields.Char(string='Level')
