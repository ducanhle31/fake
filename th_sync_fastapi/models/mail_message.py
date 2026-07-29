import logging
from odoo import api, fields
from odoo.models import BaseModel
from odoo.exceptions import UserError
from ..sync_helper_one_way import THSyncHelper
from markupsafe import Markup

_logger = logging.getLogger(__name__)

class MailMessage(BaseModel):
    _name = "mail.message"
    _inherit = ["mail.message", "th.intermediate.table"]

    def get_data_sync(self, rec,action, th_type_sync='an_hour'):
        res_id = self.env[rec.model].search([('id', '=', rec.res_id)]).id
        data = {}
        data_send = {}
        if res_id and rec.model in ['crm.lead','th.apm','th.student','sale.order']:
            if rec.model == 'sale.order':
                if not self.env['th.mapping.id'].search([
                    ('th_model_name', '=', 'sale.order'),
                    ('th_internal_id', '=', res_id),
                    ('th_system', '=', 'b2b')
                ], limit=1):
                    return {}, {}
            data = {
                'date': rec.date.isoformat() if rec.date else False,
                'author_id': 1,
                'message_type': 'comment',
                'model': rec.model,
                'res_id': res_id,
                'body': Markup(rec.body),
            }
            data_send = {
                'date': rec.date.isoformat() if rec.date else False,
                'author_id': 1,
                'message_type': 'comment',
                'model': rec.model,
                'res_id': self.sudo()._find_external_id(th_internal_id=res_id,
                                                        th_model_name=rec.model) if res_id else False,
                'body': Markup(rec.body),
            }
        return data, data_send

    def th_trigger_mail_message(self, records, action,th_type_sync='an_hour'):
        for rec in records:
            if  rec.model in ['crm.lead', 'th.apm', 'th.student', 'sale.order']:
                if rec.body == '' and not self.sudo()._find_mapping_id(th_internal_id=rec.id, th_model_name=self._name, th_system='b2b'):
                    continue
                th_data, th_data_send = self.get_data_sync(rec, action, th_type_sync)
                val = {
                    'name':'Log note',
                    'th_type_sync': 'an_hour' if th_data_send.get('model',False) in['th.apm','crm.lead'] else 'a_day',
                    'th_internal_id': rec.id,
                    'th_data': th_data,
                    'th_system': 'b2b',
                }
                if action == 'create_or_update' and th_data_send:
                    val['th_data_send'] = th_data_send
                    self.sudo().th_func_create_or_update(val)
                elif action == 'delete':
                    self.sudo().th_func_delete(val)



