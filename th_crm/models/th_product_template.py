import json
from odoo import models, fields, api, _

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    @api.model
    def default_get(self, field_list):
        result = super().default_get(field_list)
        if self._context.get('view_product_crm', False) and not result.get('project_id'):
            crm_module = self.env.ref('th_setup_parameters.th_crm_module').ids
            result['th_product_category_domain_1'] = json.dumps([('id', 'in', self.env['product.category'].search([('th_module_ids', 'in',  crm_module)]).ids)])
        return result