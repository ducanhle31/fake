from odoo import api
from odoo.models import BaseModel


class ThDividingRing(BaseModel):
    _name = "th.dividing.ring"
    _inherit = ["th.dividing.ring", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'th_origin_id': rec.th_origin_id.id if rec.th_origin_id else False,
            'th_is_partner_dividing': rec.th_is_partner_dividing,
        }
        data_send = data.copy()
        data_send.update({
            'th_origin_id': self.sudo()._find_external_id(th_internal_id=rec.th_origin_id.id, th_model_name='th.origin')  if rec.th_origin_id else False,
        })
        return data, data_send

    @api.model
    def th_trigger_dividing_ring(self, records, action):
        for rec in records:
            th_data, th_data_send = self.get_data_sync(rec)
            val = {
                'name': rec.name,
                'th_type_sync': 'ontime',
                'th_internal_id': rec.id,
                'th_data': th_data,
                'th_system': 'b2b',
            }
            if action == 'create' and rec.th_is_partner_dividing:
                val['th_data_send'] = th_data_send
                self.sudo().th_func_create_or_update(val)
            elif action == 'update':
                old_values = rec._context.get('old_values', {}).values()
                th_data_send = self.optimal_data(rec, list(old_values))
                val['th_data_send'] = th_data_send[0]
                if rec.th_is_partner_dividing and rec.th_origin_id or 'th_is_partner_dividing' in val['th_data_send'].keys():
                    self.sudo().th_func_create_or_update(val)
            elif action == 'delete':
                self.sudo().th_func_delete(val)
