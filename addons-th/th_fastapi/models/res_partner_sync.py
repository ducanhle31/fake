# -*- coding: utf-8 -*-
import logging

from odoo import models

_logger = logging.getLogger(__name__)


class ResPartnerSync(models.Model):
    _name = 'res.partner'
    _inherit = ['res.partner', 'th.b2b.sync.mixin']

    _TH_SYNC_API_TYPE = 'b2b'
    _TH_SYNC_ENDPOINT = '/api/partner'
    _TH_SYNC_FIELDS = [
        'name',
        'phone',
        'th_phone2',
        'email',
        'th_customer_code',
        'th_type_address',
        'th_new_wardname_id',
        'th_new_province_id',
        'th_permanent_new_wardname_id',
        'th_permanent_new_province_id',
    ]

    def _th_build_partner_payload(self):
        """Xây dựng payload đồng bộ thông tin partner."""
        self.ensure_one()
        return {
            'name': self.name or None,
            'phone': self.phone or None,
            'th_phone2': self.th_phone2 or None,
            'email': self.email or None,
            'th_customer_code': self.th_customer_code or None,
            'th_type_address': self.th_type_address or None,
            'th_new_wardname_code': self.th_new_wardname_id.th_code if self.th_new_wardname_id else None,
            'th_new_province_code': self.th_new_province_id.code if self.th_new_province_id else None,
            'th_permanent_new_wardname_code': self.th_permanent_new_wardname_id.th_code if self.th_permanent_new_wardname_id else None,
            'th_permanent_new_province_code': self.th_permanent_new_province_id.code if self.th_permanent_new_province_id else None,
        }

    def write(self, vals):
        result = super().write(vals)

        if self.env.context.get('th_sync') or self.env.context.get('skip_partner_sync'):
            return result
        if not any(field in vals for field in self._TH_SYNC_FIELDS):
            return result

        try:
            for rec in self:
                if not rec.th_uuid:
                    _logger.warning('res.partner id=%s không có th_uuid, bỏ qua đồng bộ partner', rec.id)
                    continue

                payload = rec._th_build_partner_payload()
                rec._th_push_to_outbox(
                    'PUT',
                    self._TH_SYNC_ENDPOINT,
                    payload,
                    api_type=self._TH_SYNC_API_TYPE,
                    th_module='other',
                )
        except Exception as e:
            _logger.error('Lỗi đồng bộ partner sang B2B: %s', str(e))

        return result
