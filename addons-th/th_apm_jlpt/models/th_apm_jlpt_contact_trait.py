import json
from odoo import fields, models, api


class ThApmJlptContactTrait(models.Model):
    _inherit = "th.apm.contact.trait"

    th_origin_jlpt_domain = fields.Char(string='Domain đặc điểm theo jlpt', compute='_compute_th_origin_jlpt')

    # domain đặc điểm theo dòng sản phẩm jlpt
    @api.depends('th_origin_id')
    def _compute_th_origin_jlpt(self):
        for record in self:
            jlpt_origin = self.env.ref('th_apm_jlpt.th_origin_jlpt')
            domain = []
            if jlpt_origin:
                domain = [('id', '=', jlpt_origin.id)]
            record.th_origin_jlpt_domain = json.dumps(domain)
