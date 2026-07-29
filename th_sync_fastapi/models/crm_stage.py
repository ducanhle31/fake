from odoo import fields, models, api

class CrmStage(models.Model):
    _name = "crm.stage"
    _inherit = ["crm.stage", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'is_won': rec.is_won if rec.is_won else False,
            'requirements': rec.requirements if rec.requirements else False,
            'th_type': rec.th_type if rec.th_type else False,
            'th_auto': rec.th_auto if rec.th_auto else False,
            'th_required_fill': rec.th_required_fill if rec.th_required_fill else False
        }
        return data, data.copy()

    @api.model
    def th_trigger_crm_stage(self, records, action):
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
