from odoo import fields, models, api

class ThApmCampaign(models.Model):
    _name = "th.apm.campaign"
    _inherit = ["th.apm.campaign", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'state': rec.state if rec.state else False,
            'th_origin_id': rec.th_origin_id.id if rec.th_origin_id else False,
            'th_divide': rec.th_divide if rec.th_divide else False,
            'is_campaign_auto': rec.is_campaign_auto if rec.is_campaign_auto else False,
            'th_apm_trait_ids': rec.th_apm_trait_ids.ids if rec.th_apm_trait_ids else False,
            'th_apm_trait_value_ids': rec.th_apm_trait_value_ids.ids if rec.th_apm_trait_value_ids else False,
        }
        data_send = data.copy()
        data_send.update({
            'th_origin_id': self.sudo()._find_external_id(th_internal_id=rec.th_origin_id.id, th_model_name='th.origin') if rec.th_origin_id else False,
            'th_apm_trait_ids': self.sudo()._find_external_id(th_internal_ids=rec.th_apm_trait_ids.ids,
                                                            th_model_name='th.apm.trait') if rec.th_apm_trait_ids else False,
            'th_apm_trait_value_ids': self.sudo()._find_external_id(th_internal_ids=rec.th_apm_trait_value_ids.ids,
                                                              th_model_name='th.apm.trait.value') if rec.th_apm_trait_value_ids else False,
        })
        return data, data_send

    @api.model
    def th_trigger_apm_campaign(self, records, action):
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
