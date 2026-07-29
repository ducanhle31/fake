from odoo import fields, models, api
import json


class ThFormioBuilder(models.Model):
    _inherit = "formio.builder"

    th_storage_location = fields.Selection(selection_add=[('crm', 'CRM')], ondelete={'crm': 'cascade'})
    th_field_default_crm_ids = fields.One2many(comodel_name="th.formio.builder.field.default.crm",
                                               inverse_name="th_formio_builder_id", string="Giá trị mặc định")

    @api.model
    def default_get(self, field_list):
        result = super().default_get(field_list)
        result['th_field_default_crm_ids'] = [(0, 0, {'th_default_value': "Giá trị mặc định"})]
        return result
