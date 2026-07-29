from odoo import fields, models, api

class APMLevel(models.Model):
    _name = "th.apm.level"
    _inherit = ["th.apm.level", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'th_description': rec.th_description if rec.th_description else False,
            'th_last_status': rec.th_last_status if rec.th_last_status else False,
            'th_first_status': rec.th_first_status if rec.th_first_status else False,
            'th_status_after_sales_care': rec.th_status_after_sales_care if rec.th_status_after_sales_care else False,
            'is_after_sale': rec.is_after_sale if rec.is_after_sale else False
        }
        return data, data.copy()

    @api.model
    def th_trigger_apm_level(self, records, action):
        for rec in records:
            th_data, th_data_send = self.get_data_sync(rec)
            val = {
                'name': rec.name,
                'th_type_sync': 'ontime',
                'th_internal_id': rec.id,
                'th_data': th_data,
                'th_system': 'b2b',
            }
            if action == 'create_or_update':
                val['th_data_send'] = th_data_send
                self.sudo().th_func_create_or_update(val)
            elif action == 'delete':
                self.sudo().th_func_delete(val)
