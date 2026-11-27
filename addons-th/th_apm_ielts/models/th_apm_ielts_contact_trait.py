import json
from odoo import fields, models, api


class ThApmIeltsContactTrait(models.Model):
    _inherit = "th.apm.contact.trait"

    th_origin_ielts_domain = fields.Char(string='Domain đặc điểm theo ielts', compute='_compute_th_origin_ielts')

    # domain đặc điểm theo dong sản phẩm ielts
    @api.depends('th_origin_id')
    def _compute_th_origin_ielts(self):
        for record in self:
            ielts_origin = self.env.ref('th_setup_parameters.th_origin_ielts')
            domain = []
            if ielts_origin:
                domain = [('id', '=', ielts_origin.id)]
            record.th_origin_ielts_domain = json.dumps(domain)

