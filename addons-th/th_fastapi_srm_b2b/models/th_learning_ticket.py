# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models

_logger = logging.getLogger(__name__)

def _get_name(value):
    if not value:
        return False
    try:
        return value[:1].name if hasattr(value, 'ids') else value
    except Exception:
        return False



class LearningTicket(models.Model):
    _name = "th.learning.ticket"
    _inherit = ["th.learning.ticket", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/learning_tickets'
    _TH_CRON_BUILDER = '_th_build_learning_ticket_payload'
    _TH_SYNC_API_TYPE = 'bsm'

    def _th_get_cron_sync_domain(self):
        """Loại trừ phiếu học tập AUM khi sync sang B2B."""
        domain = super()._th_get_cron_sync_domain()
        domain += [
            ('th_partner_id', '!=', False),
            ('th_partner_id.th_owner_id', '!=', False),
            ('th_partner_id.th_owner_id.th_type', '!=', 'aum'),
        ]
        return domain

    def _th_filter_syncable_domain(self):
        """Loại trừ phiếu học tập AUM khi sync sang B2B."""
        return self.sudo().filtered_domain([
            ('th_partner_id', '!=', False),
            ('th_partner_id.th_owner_id', '!=', False),
            ('th_partner_id.th_owner_id.th_type', '!=', 'aum')
        ])

    SYNC_FIELDS = {
        'name',
        'state',

        'th_partner_id',
        'th_partner_email',
        'th_partner_phone',
        'th_partner_phone2',
        'th_code',
        'th_origin_id',
        'th_major_id',
        'th_birthday',
        'th_class',
        'th_user_id',

        'th_care_schedule_date_from',
        'th_care_schedule_date_to',
        'th_last_check',

        'th_learning_period_id',
        'th_status_status_id',
        'th_status_status_detail_id',
        'th_learning_status_id',
        'th_status_detail_id',

        'th_status',
        'th_stop_learning_particular',
        'th_student_status_particular',
        'th_status_category_id',
        'th_internship_detail_id',
        'th_exempted_sub',
        'th_exempted_sub_detail_id',
        'th_care_schedule_of_defer',
        'th_reason_stop_learning',
        'th_stop_learning_date',
        'th_opportunity_code_crm',
        'th_semester',

        'is_vstep',
        'th_status_vstep',
        'th_on_learning_vstep',
        'th_completed_learning_vstep',

        'th_uuid',
    }

# Kiểm tra các trường cần đồng bộ
    def _need_sync_field(self, vals):
        if not vals:
            return False

        sync_fields = getattr(self, 'SYNC_FIELDS', set())

        if isinstance(vals, dict):
            return bool(set(vals.keys()) & sync_fields)

        if isinstance(vals, list):
            return any(
                isinstance(item, dict) and bool(set(item.keys()) & sync_fields)
                for item in vals
            )

        return False

    def _th_build_learning_ticket_payload(self, rec):
        """
        Xây dựng dict dữ liệu gửi lên B2B theo schema của bsm_router.
        """
        try:
            data = {
                    'name': getattr(rec, 'name', None),
                    'state': getattr(rec, 'state', None),

                    'th_student_id': getattr(rec.th_partner_id, 'th_uuid', None) if getattr(rec, 'th_partner_id', None) else False,
                    'th_partner_email': getattr(rec, 'th_partner_email', None),
                    'th_partner_phone': getattr(rec, 'th_partner_phone', None),
                    'th_partner_phone2': getattr(rec, 'th_partner_phone2', None),
                    'th_customer_code': getattr(rec, 'th_code', None),
                    'th_origin_id': getattr(rec.th_origin_id, 'th_uuid', None) if getattr(rec, 'th_origin_id', None) else False,
                    'th_major': _get_name(rec.th_major_id) if getattr(rec, 'th_major_id', None) else False,
                    'th_birthday': rec.th_birthday.isoformat() if getattr(rec, 'th_birthday', None) else False,
                    'th_class': getattr(rec, 'th_class', None),
                    'th_user': _get_name(rec.th_user_id) if getattr(rec, 'th_user_id', None) else False,

                    'th_care_schedule_date_from': rec.th_care_schedule_date_from.strftime('%Y-%m-%d') if getattr(rec, 'th_care_schedule_date_from', None) else False,
                    'th_care_schedule_date_to': rec.th_care_schedule_date_to.strftime('%Y-%m-%d') if getattr(rec, 'th_care_schedule_date_to', None) else False,
                    'th_last_check': rec.th_last_check.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_last_check', None) else False,

                    'th_learning_period': _get_name(rec.th_learning_period_id) if getattr(rec, 'th_learning_period_id', None) else False,
                    'th_status_status': _get_name(rec.th_status_status_id) if getattr(rec, 'th_status_status_id', None) else False,
                    'th_status_status_detail': _get_name(rec.th_status_status_detail_id) if getattr(rec, 'th_status_status_detail_id', None) else False,
                    'th_learning_status': _get_name(rec.th_learning_status_id) if getattr(rec, 'th_learning_status_id', None) else False,
                    'th_status_detail': _get_name(rec.th_status_detail_id) if getattr(rec, 'th_status_detail_id', None) else False,

                    'th_status': getattr(rec, 'th_status', None),
                    'th_stop_learning_particular': getattr(rec, 'th_stop_learning_particular', None),
                    'th_student_status_particular': getattr(rec.th_student_status_particular, 'th_status_student_particular', None) if getattr(rec, 'th_student_status_particular', None) else False,
                    'th_status_category': _get_name(rec.th_status_category_id) if getattr(rec, 'th_status_category_id', None) else False,
                    'th_internship_detail': _get_name(rec.th_internship_detail_id) if getattr(rec, 'th_internship_detail_id', None) else False,
                    'th_exempted_sub': getattr(rec, 'th_exempted_sub', None),
                    'th_exempted_sub_detail': _get_name(rec.th_exempted_sub_detail_id) if getattr(rec, 'th_exempted_sub_detail_id', None) else False,
                    'th_care_schedule_of_defer': _get_name(rec.th_care_schedule_of_defer) if getattr(rec, 'th_care_schedule_of_defer', None) else False,
                    'th_reason_stop_learning': getattr(rec, 'th_reason_stop_learning', None),
                    'th_stop_learning_date': rec.th_stop_learning_date.strftime('%Y-%m-%d') if getattr(rec, 'th_stop_learning_date', None) else False,
                    'th_opportunity_code_crm': getattr(rec, 'th_opportunity_code_crm', None),
                    'th_semester': getattr(rec, 'th_semester', None),

                    'is_vstep': getattr(rec, 'is_vstep', False),
                    'th_status_vstep': getattr(rec, 'th_status_vstep', None),
                    'th_on_learning_vstep': getattr(rec, 'th_on_learning_vstep', None),
                    'th_completed_learning_vstep': getattr(rec, 'th_completed_learning_vstep', None),

                    'th_uuid': getattr(rec, 'th_uuid', None),
                }
            return data
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload phiếu chăm sóc học tập: {str(e)}", {}, '_th_build_learning_ticket_payload')

    @api.model_create_multi
    def create(self, vals_list):
        """Override create để đẩy event đồng bộ vào outbox khi tạo phiếu """
        records = super().create(vals_list)

        if not self.env.context.get('th_sync'):
            for record in records._th_filter_syncable_domain():
                data = self._th_build_learning_ticket_payload(record)
                record._th_push_to_outbox('POST', '/api/learning_tickets', [data], th_module='srm')

        return records

    def write(self, vals):
        """Override write để đẩy event đồng bộ vào outbox khi cập nhật phiếu """
        need_sync = self._need_sync_field(vals)
        result = super().write(vals)
        if not need_sync or self.env.context.get('th_sync'):
            return result
        for record in self._th_filter_syncable_domain():
            if not record.th_uuid:
                _logger.warning("Phiếu chăm sóc học tập %s không có th_uuid, bỏ qua đồng bộ", record.name)
                continue

            data = self._th_build_learning_ticket_payload(record)
            record._th_push_to_outbox('PUT', '/api/learning_tickets', data, th_module='srm')

        return result

    def unlink(self):
        """Override unlink để đẩy event đồng bộ xóa vào outbox"""
        if not self.env.context.get('th_sync'):
            for rec in self._th_filter_syncable_domain():
                if not rec.th_uuid:
                    continue
                rec._th_push_to_outbox('DELETE', '/api/learning_tickets', {}, th_module='srm')

        return super().unlink()
