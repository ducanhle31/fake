from odoo import fields, models, api

class ThApmTrait(models.Model):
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
        th_data_send = data.copy()
        th_data_send.update({
            'th_origin_id': self.sudo()._find_external_id(th_internal_ids=rec.th_origin_id.ids,
                                                           th_model_name='th.origin')[0] if rec.th_origin_id else False,
        })
        th_data_send['th_apm_trait_value_ids'] = []
        for i in rec.th_apm_trait_value_ids:
            # val = {
            #     'name': i.name if i.name else False,
            # }
            trait_value = self.env['th.apm.trait.value'].th_trigger_apm_trait_value(i, 'create_or_update')
            external = self.env['th.mapping.id'].search(
                [('th_model_name', '=', 'th.apm.trait.value'), ('th_internal_id', '=', i.id)], limit=1)
            th_data_send['th_apm_trait_value_ids'].append(external.th_external_id)
        return data, th_data_send


    @api.model
    def th_trigger_apm_trait(self, records, action):
        for rec in records:
            th_data, th_data_send = self.get_data_sync(rec)
            val = {
                'name': rec.name,
                'th_type_sync': 'ontime',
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

class ThApmTraitValue(models.Model):
    _name = "th.apm.trait.value"
    _inherit = ["th.apm.trait.value", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False
        }
        return data

    @api.model
    def th_trigger_apm_trait_value(self, records, action):
        for rec in records:
            th_data = self.get_data_sync(rec)
            val = {
                'name': rec.name,
                'th_type_sync': 'ontime',
                'th_internal_id': rec.id,
                'th_data': th_data,
                'th_system': 'b2b',
            }
            if action == 'create_or_update':
                val['th_data_send'] = th_data
                self.sudo().th_func_create_or_update(val)
            elif action == 'delete':
                self.sudo().th_func_delete(val)


class ThApmContactTrait(models.Model):
    _name = "th.apm.contact.trait"
    _inherit = ["th.apm.contact.trait", "th.intermediate.table"]

    def map_data_apm_contact_trait_from_sync(self, data_send):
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
            'th_origin_id': rec.th_origin_id.id if rec.th_origin_id else False,
            'th_apm_trait_id': rec.th_apm_trait_id.id if rec.th_apm_trait_id else False,
            'th_apm_trait_value_ids': rec.th_apm_trait_value_ids.ids if rec.th_apm_trait_value_ids else False,
        }
        data_send = data.copy()
        th_origin_id = self.sudo()._find_external_id(th_internal_ids=rec.th_origin_id.ids, th_model_name='th.origin')
        th_apm_trait_id = self.sudo()._find_external_id(th_internal_ids=rec.th_apm_trait_id.ids, th_model_name='th.apm.trait')
        th_apm_trait_value_ids = self.sudo()._find_external_id(th_internal_ids=rec.th_apm_trait_value_ids.ids, th_model_name='th.apm.trait.value')
        data_send.update({
            'th_origin_id': th_origin_id[0] if rec.th_origin_id and th_origin_id else False,
            'th_apm_trait_id': th_apm_trait_id[0] if rec.th_apm_trait_id and th_apm_trait_id else False,
            'th_apm_trait_value_ids': [th_apm_trait_value_ids[0]] if rec.th_apm_trait_value_ids and th_apm_trait_value_ids else []
        })
        return data, data_send

    @api.model
    def th_trigger_apm_contact_trait(self, records, action, th_type_sync='ontime'):
        for rec in records:
            th_data, th_data_send = self.get_data_sync(rec)
            val = {
                'name': 'Đặc điểm liên hệ',
                'th_type_sync': th_type_sync,
                'th_internal_id': rec.id,
                # 'th_module_id': self.env.ref('th_setup_parameters.th_apm_module').id,
                'th_data': th_data,
                'th_system': 'b2b',
            }
            if action == 'create_or_update':
                val['th_data_send'] = th_data_send
                self.sudo().th_func_create_or_update(val)
            elif action == 'delete':
                self.sudo().th_func_delete(val)
