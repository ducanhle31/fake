import logging

from odoo import api, models, fields

_logger = logging.getLogger(__name__)


def _th_prepare_sync_payload(value):
    """Giữ giá trị False trong payload để hệ thống đích có thể xóa dữ liệu cũ."""
    if isinstance(value, dict):
        return {key: _th_prepare_sync_payload(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_th_prepare_sync_payload(item) for item in value]
    return False if value is None else value


def _get_name(value):
    if not value:
        return False
    try:
        return value[:1].name if hasattr(value, 'ids') else value
    except Exception:
        return False

def _get_id(value):
    if not value:
        return None
    try:
        return value[:1].id if hasattr(value, 'ids') else value
    except Exception:
        return None

def _get_uuid(value):
    if not value:
        return None
    try:
        rec = value[:1] if hasattr(value, "ids") else value
        return getattr(rec, "th_uuid", None)
    except Exception:
        return None

def _get_selection_label(rec, field_name):
    value = rec[field_name]
    if not value:
        return None
    return dict(rec._fields[field_name].selection).get(value)

class Student(models.Model):
    _name = "th.student"
    _inherit = ['th.student', 'th.b2b.cron.sync.mixin']
    
    _TH_CRON_ENDPOINT = '/api/students'
    _TH_CRON_BUILDER = '_th_build_student_payload'
    _TH_SYNC_API_TYPE = 'bsm'
    
    def _th_get_cron_sync_domain(self):
        """Loại trừ sinh viên AUM khi sync sang B2B."""
        domain = super()._th_get_cron_sync_domain()
        domain.append(('th_owner_id.th_type', '!=', 'aum'))
        return domain

    def _th_filter_syncable_domain(self):
        """Loại trừ sinh viên AUM khi sync sang B2B."""
        return self.sudo().filtered_domain([
            ('th_uuid', '!=', False),
            ('th_owner_id', '!=', False),
            ('th_owner_id.th_type', '!=', 'aum')
        ])

    SYNC_FIELDS = {
        'name',
        'state',

        'th_partner_id',
        'th_student_name',
        'th_birthday',
        'th_stop_learning_date',
        'th_partner_email',
        'th_partner_phone',
        'th_partner_phone2',
        'th_code',
        'th_gender',
        'th_ethnicity_id',
        'th_religion_id',
        'th_place_of_birth_id',
        'street',
        'th_street',
        'th_status',
        'th_fee_status_particular',
        'th_on_learning_vstep',
        'th_completed_learning_vstep',
        'th_stop_learning_particular',

        'th_major_id',
        'th_user_id',
        'th_semester',
        'th_class',
        'th_number_of_credits',
        'th_CRM_refund_has_been_created',
        'th_need_paid',
        'th_specialization_class',
        'th_student_code',
        'th_reason_stop_learning',
        'th_paid_address',
        'th_care_schedule_of_defer',
        'th_status_category_id',
        'th_student_status_particular',
        'th_source_group_id',

        'th_status_status_id',
        'th_status_status_detail_id',
        'th_learning_status_id',
        'th_status_detail_id',

        'th_fee_status',
        'th_fee_period_type',
        'th_tuition_period_id',
        'th_product_id',

        'currency_id',
        'th_amount',
        'th_status_payment',
        'th_credit_unit_price',
        'th_total_received',
        'th_total_received_excessive',
        'th_opportunity_code_crm',
        'th_total_missing',

        'th_subject_ids',
        'sale_order_ids',

        'th_origin_id',
        'th_owner_id',

        'th_care_schedule_date_from',
        'th_care_schedule_date_to',
        'th_last_check',

        'th_uuid',

        'th_new_ward_id',
        'th_new_state_id',
        'th_permanent_new_label_street',
        'th_permanent_new_ward_id',
        'th_permanent_new_state_id',
    }

    def _need_sync_student(self, vals):
        if not vals:
            return False
        if isinstance(vals, dict):
            return bool(set(vals.keys()) & self.SYNC_FIELDS)
        if isinstance(vals, list):
            return any(isinstance(item, dict) and bool(set(item.keys()) & self.SYNC_FIELDS) for item in vals)
        return False

    def _th_build_student_payload(self, rec):
        rec.ensure_one()
        try:
            return _th_prepare_sync_payload({
                    'name': getattr(rec, 'name', None),
                    'state': getattr(rec, 'state', None),

                    'th_partner_id': getattr(rec.th_partner_id, 'th_uuid', None) if getattr(rec, 'th_partner_id', None) else False,
                    'th_student_name': getattr(rec, 'th_student_name', None),
                    'th_birthday': rec.th_birthday.isoformat() if getattr(rec, 'th_birthday', None) else False,
                    'th_stop_learning_date': rec.th_stop_learning_date.isoformat() if getattr(rec, 'th_stop_learning_date', None) else False,
                    'th_partner_email': getattr(rec, 'th_partner_email', None),
                    'th_partner_phone': getattr(rec, 'th_partner_phone', None),
                    'th_partner_phone2': getattr(rec, 'th_partner_phone2', None),
                    'th_opportunity_code_crm': getattr(rec, 'th_opportunity_code_crm', None),
                    'th_code': getattr(rec, 'th_code', None),

                    'th_major': _get_name(rec.th_major_id) if getattr(rec, 'th_major_id', None) else False,
                    'th_user': _get_name(rec.th_user_id) if getattr(rec, 'th_user_id', None) else False,
                    'th_semester': getattr(rec, 'th_semester', None),
                    'th_class': getattr(rec, 'th_class', None),
                    'th_number_of_credits': getattr(rec, 'th_number_of_credits', None),

                    'th_CRM_refund_has_been_created': getattr(rec, 'th_CRM_refund_has_been_created', False),
                    'th_need_paid': getattr(rec, 'th_need_paid', False),

                    'th_specialization_class': getattr(rec, 'th_specialization_class', None),
                    'th_student_code': getattr(rec, 'th_student_code', None),
                    'th_reason_stop_learning': getattr(rec, 'th_reason_stop_learning', None),
                    'th_paid_address': getattr(rec, 'th_paid_address', None),
                    'th_care_schedule_of_defer': _get_name(rec.th_care_schedule_of_defer) if getattr(rec, 'th_care_schedule_of_defer', None) else False,
                    'th_status_category': _get_name(rec.th_status_category_id) if getattr(rec, 'th_status_category_id', None) else False,
                    'th_student_status_particular': _get_name(rec.th_student_status_particular) if getattr(rec, 'th_student_status_particular', None) else False,
                    'th_source_group': _get_name(rec.th_source_group_id) if getattr(rec, 'th_source_group_id', None) else False,

                    'th_status_status': _get_name(rec.th_status_status_id) if getattr(rec, 'th_status_status_id', None) else False,
                    'th_status_status_detail': _get_name(rec.th_status_status_detail_id) if getattr(rec, 'th_status_status_detail_id', None) else False,
                    'th_learning_status': _get_name(rec.th_learning_status_id) if getattr(rec, 'th_learning_status_id', None) else False,
                    'th_status_detail': _get_name(rec.th_status_detail_id) if getattr(rec, 'th_status_detail_id', None) else False,

                    'th_fee_status': _get_selection_label(rec, 'th_fee_status') if getattr(rec, 'th_fee_status', None) else False,
                    'th_fee_period_type': getattr(rec, 'th_fee_period_type', None),
                    'th_tuition_period': _get_name(rec.th_tuition_period_id) if getattr(rec, 'th_tuition_period_id', None) else False,
                    'th_product': _get_name(rec.th_product_id) if getattr(rec, 'th_product_id', None) else False,

                    'currency_id': getattr(rec.currency_id, 'id', False) if getattr(rec, 'currency_id', None) else False,
                    'th_amount': getattr(rec, 'th_amount', None),
                    'th_status_payment': getattr(rec, 'th_status_payment', False),
                    'th_credit_unit_price': getattr(rec, 'th_credit_unit_price', None),
                    'th_total_received': getattr(rec, 'th_total_received', None),
                    'th_total_received_excessive': getattr(rec, 'th_total_received_excessive', None),
                    'th_total_missing': getattr(rec, 'th_total_missing', None),

                    'th_subject': ', '.join(rec.th_subject_ids.mapped('name')) if getattr(rec, 'th_subject_ids', None) else False,
                    'th_sale_order_ids': getattr(rec.sale_order_ids, 'ids', False) if getattr(rec, 'sale_order_ids', None) else False,

                    'th_origin_id': _get_uuid(rec.th_origin_id) if getattr(rec, 'th_origin_id', None) else False,
                    'th_owner_id': _get_uuid(rec.th_owner_id) if getattr(rec, 'th_owner_id', None) else False,

                    'th_care_schedule_date_from': rec.th_care_schedule_date_from.strftime('%Y-%m-%d') if getattr(rec, 'th_care_schedule_date_from', None) else False,
                    'th_care_schedule_date_to': rec.th_care_schedule_date_to.strftime('%Y-%m-%d') if getattr(rec, 'th_care_schedule_date_to', None) else False,
                    'th_last_check': rec.th_last_check.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_last_check', None) else False,

                    'th_uuid': getattr(rec, 'th_uuid', None),

                    'th_new_ward': _get_name(rec.th_new_ward_id) if getattr(rec, 'th_new_ward_id', None) else False,
                    'th_new_state': _get_name(rec.th_new_state_id) if getattr(rec, 'th_new_state_id', None) else False,
                    'th_permanent_new_label_street': getattr(rec, 'th_permanent_new_label_street', None),
                    'th_permanent_new_ward': _get_name(rec.th_permanent_new_ward_id) if getattr(rec, 'th_permanent_new_ward_id', None) else False,
                    'th_permanent_new_state': _get_name(rec.th_permanent_new_state_id) if getattr(rec, 'th_permanent_new_state_id', None) else False,

                    'th_ethnicity': getattr(rec.th_ethnicity_id, 'name', None) or None,
                    'th_religion': getattr(rec.th_religion_id, 'name', None) or None,
                    'th_gender': getattr(rec, 'th_gender', None) or None,
                    'th_place_of_birth': getattr(rec.th_place_of_birth_id, 'name', None) or None,
                    'street': getattr(rec, 'street', None),
                    'th_street': getattr(rec, 'th_street', None),
                    'th_fee_status_particular': getattr(rec.th_fee_status_particular, 'th_fee_status_particular', None) or None,
                    'th_status': getattr(rec, 'th_status', None) or None,
                    'th_on_learning_vstep': getattr(rec, 'th_on_learning_vstep', False),
                    'th_completed_learning_vstep': getattr(rec, 'th_completed_learning_vstep', False),
                    'th_stop_learning_particular': getattr(rec, 'th_stop_learning_particular', False),
                })
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload sinh viên ID {rec.id}: {str(e)}", {},
                          '_th_build_student_payload')
            return {}

    @api.model_create_multi
    def create(self, vals_list):
        """Override create để đẩy event đồng bộ vào outbox khi tạo sinh viên"""

        vals_list = [dict(vals) for vals in vals_list]

        self = self.with_context(skip_student_sync=True)
        records = super().create(vals_list)

        if self.env.context.get('th_sync'):
            return records

        for record in records._th_filter_syncable_domain():
            if not record.th_uuid:
                _logger.warning("Sinh viên %s không có th_uuid, bỏ qua đồng bộ", record.name)
                continue

            data = record._th_build_student_payload(record)
            record._th_push_to_outbox('POST', '/api/students', [data], th_module='srm')

        return records

    def write(self, vals):
        """Override write để đẩy event đồng bộ vào outbox khi cập nhật sinh viên"""

        need_sync = self._need_sync_student(vals)

        result = super(Student, self).write(vals)

        if not need_sync or self.env.context.get('th_sync') or self.env.context.get('skip_student_sync'):
            return result

        for record in self._th_filter_syncable_domain():
            if not record.th_uuid:
                _logger.warning("Sinh viên %s không có th_uuid, bỏ qua đồng bộ", record.name)
                continue

            data = record._th_build_student_payload(record)
            record._th_push_to_outbox('PUT', '/api/students', data, th_module='srm')

        return result

    def unlink(self):
        """Override unlink để đẩy event đồng bộ xóa vào outbox"""

        if self.env.context.get('th_sync') or self.env.context.get('skip_student_sync'):
            return super().unlink()

        for rec in self._th_filter_syncable_domain():
            if not rec.th_uuid:
                continue
            rec._th_push_to_outbox('DELETE', '/api/students', {}, th_module='srm')

        return super().unlink()
