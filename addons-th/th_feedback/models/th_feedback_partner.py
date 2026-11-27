from odoo import models, fields, api 


class thFeedbackPartner(models.Model):
    _name = 'th.feedback.partner'
    _description = 'Cấu hình đối tác'

    name = fields.Char(string='Mã đối tác')
    th_origin_id = fields.Many2one('th.origin', string='Tên đối tác', ondelete='restrict')
    th_code_id = fields.Char(string='Mã đối tác', compute='_compute_th_code_id')
    th_major_ids = fields.Many2many('th.major', string='Ngành học', ondelete='restrict')
    th_description = fields.Text(string='Mô tả')


    @api.onchange('th_origin_id')
    def onchange_th_origin_id(self):
        if self.th_origin_id:
            self.name = self.th_origin_id.th_code
            
    
    @api.depends('th_origin_id')
    def _compute_th_code_id(self):
        for rec in self:
            rec.th_code_id = rec.th_origin_id.th_code
