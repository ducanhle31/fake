import logging
from odoo import api, fields
from odoo.models import BaseModel
from odoo.exceptions import UserError
from ..sync_helper_one_way import THSyncHelper

_logger = logging.getLogger(__name__)

class ThCountryDistrict(BaseModel):
    _name = 'th.country.district'
    _inherit = ["th.country.district", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'th_ref': rec.th_ref if rec.th_ref else False,
            'th_state_id': rec.th_state_id.id if rec.th_state_id else False,
        }
        data_send = data.copy()
        data_send.update({
            'name': rec.name if rec.name else False,
            'th_ref': rec.th_ref if rec.th_ref else False,
            'th_state_id': self.sudo()._find_external_id(th_internal_id=rec.th_state_id.id,
                                                         th_model_name='res.country.state') if rec.th_state_id else False,
        })
        return data, data_send

    @api.model
    def th_trigger_country_district(self, records, action):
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




class ThInfoChannel(BaseModel):
    _name = 'th.country.ward'
    _inherit = ["th.country.ward", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'th_ref': rec.th_ref if rec.th_ref else False,
            'th_district_id': rec.th_district_id.id if rec.th_district_id else False,
        }
        data_send = data.copy()
        data_send.update({
            'name': rec.name if rec.name else False,
            'th_ref': rec.th_ref if rec.th_ref else False,
            'th_district_id': self.sudo()._find_external_id(th_internal_id=rec.th_district_id.id,
                                                         th_model_name='th.country.district') if rec.th_district_id else False,
        })
        return data, data_send

    @api.model
    def th_trigger_country_ward(self, records, action):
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

class FeeStatus(BaseModel):
    _name = "res.country.state"
    _inherit = ["res.country.state", "th.intermediate.table"]
    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'name': rec.name if rec.name else False,
            'code': rec.code if rec.code else False,
            'country_id': rec.country_id.code if rec.country_id else False,
        }
        data_send = {
             'name': rec.name if rec.name else False,
            'code': rec.code if rec.code else False,
            'country_id': rec.country_id.code if rec.country_id else False,
        } if is_mapping else None
        return data, data_send

    @api.model
    def th_trigger_country_state(self, records, action):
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

