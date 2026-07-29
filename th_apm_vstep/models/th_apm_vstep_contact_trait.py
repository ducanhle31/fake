import json
from odoo import fields, models, api


class ThApmVstepContactTrait(models.Model):
    _inherit = "th.apm.contact.trait"

    th_origin_id_domain = fields.Char(string='Domain đặc điểm theo vstep', compute='_compute_th_origin_vstep')

    # domain đặc điểm theo dong sản phẩm vstep
    @api.depends('th_origin_id')
    def _compute_th_origin_vstep(self):
        for record in self:
            vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
            if vstep_origin:
                domain= [('id', '=', vstep_origin.id)]
                record.th_origin_id_domain = json.dumps(domain)

