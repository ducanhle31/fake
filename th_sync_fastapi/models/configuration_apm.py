from odoo import fields, models, api

class ThApmCampaign(models.Model):
    _name = "th.apm.trait"
    _inherit = ["th.apm.trait", "th.intermediate.table"]

    def map_data_apm_trait_from_sync(self, data_send):
        data = data_send.copy()
        data.update({
            'th_origin_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_origin_id'),
                                                        th_model_name='th.origin'),
            'th_apm_trait_value_ids': self.sudo()._find_internal_id(
                th_external_id=[item['name'] for item in data_send.get('th_apm_trait_value_ids', []) if 'name' in item],
                th_model_name='th.apm.trait.value'),
        })
        return data

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'th_origin_id': rec.th_origin_id.id if rec.th_origin_id else False,
            'th_apm_trait_value_ids': rec.th_apm_trait_value_ids.ids if rec.th_apm_trait_value_ids else False,
        }
        data_send = data.copy()
        data_send.update({
            'th_origin_id': self.sudo()._find_external_id(th_internal_ids=rec.th_origin_id.ids,
                                                           th_model_name='th.origin')[0] if rec.th_origin_id else False,
        })
        data_send['th_apm_trait_value_ids'] = []
        for i in rec.th_apm_trait_value_ids:
            val = {
                'name': i.name if i.name else False,
            }
            data_send['th_apm_trait_value_ids'].append(val)
        return data, data_send

    @api.model
    def th_trigger_apm_trait(self, records, action, th_type_sync='ontime'):
        for rec in records:
            th_data, th_data_send = self.get_data_sync(rec)
            val = {
                'name': rec.name,
                'th_type_sync': th_type_sync,
                'th_internal_id': rec.id,
                'th_module_id': self.env.ref('th_setup_parameters.th_apm_module').id,
                'th_data': th_data,
                'th_system': 'b2b',
            }
            if action == 'create_or_update':
                val['th_data_send'] = th_data_send
                self.sudo().th_func_create_or_update(val)
            elif action == 'delete':
                self.sudo().th_func_delete(val)
