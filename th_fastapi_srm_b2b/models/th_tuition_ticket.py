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

class TuitionTicket(models.Model):
    _name = "th.tuition.ticket"
    _inherit = ['th.tuition.ticket', 'th.b2b.cron.sync.mixin']
    
    _TH_CRON_ENDPOINT = '/api/tuition_tickets'
    _TH_CRON_BUILDER = '_th_build_tuition_ticket_payload'
    _TH_SYNC_API_TYPE = 'bsm'

    def _th_get_cron_sync_domain(self):
        """Loại trừ phiếu học phí AUM khi sync sang B2B."""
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
            ('th_partner_id.th_owner_id.th_type', '!=', 'aum'),
        ])

    SYNC_FIELDS = {
        'name',
        'state',

        'th_partner_id',
        'th_student_name',
        'th_birthday',
        'th_partner_email',
        'th_partner_phone',
        'th_partner_phone2',
        'th_code',

        'th_major_id',
        'th_user_id',
        'th_semester',
        'th_class',
        'th_number_of_credits',

        'th_status_status_id',
        'th_status_status_detail_id',
        'th_learning_status_id',
        'th_status_detail_id',

        'th_fee_status',
        'th_fee_status_particular_id',
        'th_fee_period_type',
        'th_tuition_period_id',
        'th_product_id',

        'currency_id',
        'th_identifier_code',
        'th_amount',
        'th_status_payment',
        'th_credit_unit_price',
        'th_total_received',
        'th_total_received_excessive',
        'th_total_missing',

        'th_subject_ids',
        'sale_order_ids',
        'th_origin_id',

        'th_care_schedule_date_from',
        'th_care_schedule_date_to',
        'th_last_check',

        'th_uuid',
    }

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

    def _th_build_tuition_ticket_payload(self, rec):
        """
        Xây dựng dict dữ liệu theo schema của bsm_router.
        """
        try:
            data = {
                'name': getattr(rec, 'name', None),
                'state': getattr(rec, 'state', None),

                'th_student_id': getattr(rec.th_partner_id, 'th_uuid', None) if getattr(rec, 'th_partner_id',
                                                                                        None) else False,
                'th_student_name': getattr(rec, 'th_student_name', None),
                'th_birthday': rec.th_birthday.isoformat() if getattr(rec, 'th_birthday', None) else False,
                'th_partner_email': getattr(rec, 'th_partner_email', None),
                'th_partner_phone': getattr(rec, 'th_partner_phone', None),
                'th_partner_phone2': getattr(rec, 'th_partner_phone2', None),
                'th_code': getattr(rec, 'th_code', None),

                'th_major': _get_name(rec.th_major_id) if getattr(rec, 'th_major_id', None) else False,
                'th_user': _get_name(rec.th_user_id) if getattr(rec, 'th_user_id', None) else False,
                'th_semester': getattr(rec, 'th_semester', None),
                'th_identifier_code': getattr(rec, 'th_identifier_code', None),
                'th_quantity': getattr(rec, 'th_quantity', None),
                'th_class': getattr(rec, 'th_class', None),
                'th_number_of_credits': getattr(rec, 'th_number_of_credits', None) if getattr(rec, 'th_number_of_credits',None) is not None else None,

                'th_status_status': _get_name(rec.th_status_status_id) if getattr(rec, 'th_status_status_id',
                                                                                  None) else False,
                'th_status_status_detail': _get_name(rec.th_status_status_detail_id) if getattr(rec,
                                                                                                'th_status_status_detail_id',
                                                                                                None) else False,
                'th_learning_status': _get_name(rec.th_learning_status_id) if getattr(rec, 'th_learning_status_id',
                                                                                      None) else False,
                'th_status_detail': _get_name(rec.th_status_detail_id) if getattr(rec, 'th_status_detail_id',
                                                                                  None) else False,

                'th_fee_status': _get_selection_label(rec, 'th_fee_status') if getattr(rec, 'th_fee_status',
                                                                                       None) else False,
                'th_fee_status_particular': getattr(rec.th_fee_status_particular_id, 'th_fee_status_particular', None) if getattr(rec, 'th_fee_status_particular_id', None) else False,
                'th_fee_period_type': getattr(rec, 'th_fee_period_type', None),
                'th_tuition_period': _get_name(rec.th_tuition_period_id) if getattr(rec, 'th_tuition_period_id',
                                                                                    None) else False,
                'th_product': _get_name(rec.th_product_id) if getattr(rec, 'th_product_id', None) else False,

                'currency_id': getattr(rec.currency_id, 'id', None) if getattr(rec, 'currency_id', None) else False,

                'th_amount': getattr(rec, 'th_amount', None),
                'th_status_payment': getattr(rec, 'th_status_payment', None),
                'th_credit_unit_price': getattr(rec, 'th_credit_unit_price', None),
                'th_total_received': getattr(rec, 'th_total_received', None),
                'th_total_received_excessive': getattr(rec, 'th_total_received_excessive', None),
                'th_total_missing': getattr(rec, 'th_total_missing', None),

                'th_subject': ', '.join(rec.th_subject_ids.mapped('name')) if getattr(rec, 'th_subject_ids',
                                                                                      None) else False,
                'th_subject_code': getattr(rec, 'th_subject_code', None),
                # 'th_sale_order_ids': getattr(rec.sale_order_ids, 'ids', None) if getattr(rec, 'sale_order_ids',
                #                                                                          None) else False,
                'th_origin_id': _get_uuid(rec.th_origin_id) if getattr(rec, 'th_origin_id', None) else False,

                'th_care_schedule_date_from': rec.th_care_schedule_date_from.strftime('%Y-%m-%d') if getattr(rec,
                                                                                                             'th_care_schedule_date_from',
                                                                                                             None) else False,
                'th_care_schedule_date_to': rec.th_care_schedule_date_to.strftime('%Y-%m-%d') if getattr(rec,
                                                                                                         'th_care_schedule_date_to',
                                                                                                         None) else False,
                'th_last_check': rec.th_last_check.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_last_check',
                                                                                            None) else False,

                'th_uuid': getattr(rec, 'th_uuid', None),
            }
            return data
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload phiếu học phí: {str(e)}", {}, '_th_build_tuition_ticket_payload')

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        if self.env.context.get('th_sync'):
            return records

        for record in records._th_filter_syncable_domain():
            data = record._th_build_tuition_ticket_payload(record)
            record._th_push_to_outbox('POST', '/api/tuition_tickets', [data], th_module='srm')

        return records

    def write(self, vals):
        need_sync = self._need_sync_field(vals)

        result = super().write(vals)

        if not need_sync or self.env.context.get('th_sync'):
            return result

        for record in self._th_filter_syncable_domain():
            data = record._th_build_tuition_ticket_payload(record)
            record._th_push_to_outbox('PUT', '/api/tuition_tickets', data, th_module='srm')

        return result

    def unlink(self):
        if self.env.context.get('th_sync'):
            return super().unlink()

        for rec in self._th_filter_syncable_domain():
            rec._th_push_to_outbox('DELETE', '/api/tuition_tickets', {}, th_module='srm')

        return super().unlink()