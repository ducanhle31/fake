import json
from odoo import fields, models, api


class ThApmHskContactTrait(models.Model):
    _inherit = "th.apm.contact.trait"

    th_origin_hsk_domain = fields.Char(string='Domain đặc điểm theo hsk', compute='_compute_th_origin_hsk')

    # domain đặc điểm theo dòng sản phẩm hsk
    @api.depends('th_origin_id')
    def _compute_th_origin_hsk(self):
        for record in self:
            hsk_origin = self.env.ref('th_setup_parameters.th_origin_hsk')
            domain = []
            if hsk_origin:
                domain = [('id', '=', hsk_origin.id)]
            record.th_origin_hsk_domain = json.dumps(domain)

