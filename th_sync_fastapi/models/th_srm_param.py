
import logging
from odoo import api, fields
from odoo.models import BaseModel
from odoo.exceptions import UserError
from ..sync_helper_one_way import THSyncHelper

_logger = logging.getLogger(__name__)



class StatusStudentParticular(BaseModel):
    _name  = "th.status.student.particular"
    _inherit = ["th.status.student.particular", "th.intermediate.table"]

    th_id_b2b = fields.Char("Id bên b2b")


    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'th_status_student_particular': rec.th_status_student_particular if rec.th_status_student_particular else False,
            'th_status': rec.th_status if rec.th_status else False,
            'th_stop_learning_particular': rec.th_stop_learning_particular if rec.th_stop_learning_particular else False,
        }
        data_send = {
            'th_status_student_particular': rec.th_status_student_particular if rec.th_status_student_particular else False,
            'th_status': rec.th_status if rec.th_status else False,
            'th_stop_learning_particular': rec.th_stop_learning_particular if rec.th_stop_learning_particular else False,
        } if is_mapping else None
        return data, data_send
    @api.model
    def th_trigger_status_particular(self, records, action):
        for rec in records:
            th_data, th_data_send = self.get_data_sync(rec)
            val = {
                'name': rec.th_status_student_particular,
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
    _name = "th.fee.status.particular"
    _inherit = ["th.fee.status.particular", "th.intermediate.table"]
    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'th_fee_status_particular': rec.th_fee_status_particular if rec.th_fee_status_particular else False,
            'th_fee_status': rec.th_fee_status if rec.th_fee_status else False,
        }
        data_send = {
            'th_fee_status_particular': rec.th_fee_status_particular if rec.th_fee_status_particular else False,
            'th_fee_status': rec.th_fee_status if rec.th_fee_status else False,
        } if is_mapping else None
        return data, data_send

    @api.model
    def th_trigger_fee_status(self, records, action):
        for rec in records:
            th_data, th_data_send = self.get_data_sync(rec)
            val = {
                'name': rec.th_fee_status_particular,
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
    _name = "th.exempted.subject"
    _inherit = ["th.exempted.subject", "th.intermediate.table"]
    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'name': rec.name if rec.name else False,
        }
        data_send = {
            'name': rec.name if rec.name else False,
        } if is_mapping else None
        return data, data_send

    @api.model
    def th_trigger_exempted_subject(self, records, action):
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



