from odoo import fields, models, api

class APMTeam(models.Model):
    _name = "th.apm.team"
    _inherit = ["th.apm.team", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'th_description': rec.th_description if rec.th_description else False,
        }
        return data, data.copy()

    @api.model
    def th_trigger_apm_team(self, records, action):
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
