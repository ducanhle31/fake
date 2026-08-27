from odoo import fields, models, api
from ..sync_helper_one_way import THSyncHelper


class InternshipConditions(models.Model):
    _name = "th.internship.conditions"
    _inherit = ["th.internship.conditions", "th.intermediate.table"]

    th_internship_conditions_b2b_id = fields.Integer("Id điều kiện thực tập B2B", copy=False)

    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'name': rec.name if rec.name else False,
        }
        data_send = data.copy()
        return data, data_send

    @api.model
    def th_trigger_internship_conditions(self, records, action):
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

class ExemptedSubject(models.Model):
    _name = "th.exempted.subject"
    _inherit = ["th.exempted.subject", "th.intermediate.table"]

    th_exempted_subject_b2b_id = fields.Integer("Id tình trạng miễn môn B2B", copy=False)

    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'name': rec.name if rec.name else False,
        }
        data_send = data.copy()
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

class SubjectRegistrationStatus(models.Model):
    _name = "th.subject.registration.status"
    _inherit = ["th.subject.registration.status", "th.intermediate.table"]

    th_subject_registration_status_b2b_id = fields.Integer("Id đăng ký môn B2B", copy=False)

    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'name': rec.name if rec.name else False,
        }
        data_send = data.copy()
        return data, data_send

    @api.model
    def th_trigger_subject_registration_status(self, records, action):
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


class StudentStatusDetail(models.Model):
    _name = "th.student.status.detail"
    _inherit = ["th.student.status.detail", "th.intermediate.table"]
    th_student_status_detail_b2b_id = fields.Integer("Id tình trạng học tập chi tiết B2B", copy=False)
    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'name': rec.name if rec.name else False,
            'th_student_status_id': rec.th_student_status_id.id if rec.th_student_status_id else False,
        }
        th_data_send = data.copy()
        th_data_send.update({
            'th_student_status_id': self.sudo()._find_external_id(th_internal_id=rec.th_student_status_id.id,
                                                                  th_model_name='th.student.status') if rec.th_student_status_id else False
        })
        return data, th_data_send
    @api.model
    def th_trigger_th_student_status_detail(self, records, action):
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



class StudentStatus(models.Model):
    _name = "th.student.status"
    _inherit = ["th.student.status", "th.intermediate.table"]
    th_student_status_b2b_id = fields.Integer("Id tình trạng học tập B2B", copy=False)

    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'name': rec.name if rec.name else False,
            'th_status_detail_ids': rec.th_status_detail_ids.ids if rec.th_status_detail_ids else False,

        }
        th_data_send = data.copy()
        if th_data_send.get('th_status_detail_ids', []):
            updated_status_detail_ids = []
            for rec in th_data_send.get('th_status_detail_ids', []):
                external_id = self.sudo()._find_external_id(th_internal_id=rec,
                                                            th_model_name='th.student.status.detail') if rec else False
                if external_id:
                    updated_status_detail_ids.append(external_id)
            if updated_status_detail_ids:
                th_data_send['th_status_detail_ids'] = updated_status_detail_ids
        return data, th_data_send
    @api.model
    def th_trigger_th_student_status(self, records, action):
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
