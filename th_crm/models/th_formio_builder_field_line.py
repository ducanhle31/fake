from odoo import fields, models, api, _


class ThFormioBuilderFieldLine(models.Model):
    _name = 'th.formio.builder.field.aff.default.line'
    _description = 'Chi tiết cấu hình trường và vòng chia cho Form nhúng'

    th_formio_default_id = fields.Many2one('th.formio.builder.field.aff.default', string='Form nhúng', ondelete='cascade')
    th_origin_id = fields.Many2one('th.origin', string="Trường học")
    th_dividing_ring_id = fields.Many2one('th.dividing.ring', string="Vòng chia")

