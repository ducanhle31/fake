from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
import requests
import json
import logging


_logger = logging.getLogger(__name__)

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _log_api(self, state, description, input_data, function_name):
        self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': str(input_data),
            'th_function_call': function_name,
            'is_log_fast_api': True,
        })

    def write(self, vals):
        res = super().write(vals)

        if self.env.context.get('skip_aff_sync'):
            return res
        orders = self

        orders._update_th_utm_source()

        completed_or_paid = orders.filtered(
            lambda o: o.th_status == 'completed' or o.th_payment_invoice_status == 'paid'
        )
        if completed_or_paid:
            to_create_aff = completed_or_paid.filtered(lambda o: not o.th_api_aff_order_id)
            if to_create_aff:
                to_create_aff._trigger_affiliate_create()
            if 'th_status' in vals:
                completed_or_paid._trigger_affiliate_status_update(vals.get('th_status'))

        return res

    def _update_th_utm_source(self):
        for order in self:
            if order.th_utm_source:
                continue

            th_utm_source = False

            if order.th_sale_order == 'apm' and order.th_apm_id.th_partner_reference_id:
                th_utm_source = order.th_apm_id.th_partner_reference_id.th_affiliate_code

            elif order.th_sale_order == 'crm' and order.opportunity_id.th_affiliate_code:
                th_utm_source = order.opportunity_id.th_affiliate_code

            if th_utm_source:
                order.with_context(skip_aff_sync=True).write({
                    'th_utm_source': th_utm_source
                })

    def _trigger_affiliate_create(self):
        orders = self.filtered(lambda o:
                               o.th_sale_order in ['apm', 'crm']
                               and o.state == 'sale'
                               and o.th_utm_source
                               and not o.th_api_aff_order_id
                               )
        if orders:
            orders._sync_affiliate_order()

    def _trigger_affiliate_status_update(self, new_status):
        orders = self.filtered(lambda o:
                               o.th_api_aff_order_id
                               and o.th_status == new_status
                               )
        if orders:
            orders._sync_affiliate_order_status()

    def _sync_affiliate_order(self):
        for order in self:
            if not order.th_utm_source:
                continue

            products = [{
                "name": line.product_id.name,
                "th_price": line.price_unit,
                "default_code": line.product_id.default_code or ""
            } for line in order.order_line]

            request_data = [{
                "name": order.name,
                "th_customer": order.partner_id.name,
                "th_customer_code": order.partner_id.th_customer_code or "",
                "th_state": order.th_status,
                "th_date_order": order.date_order.strftime("%Y-%m-%d %H:%M:%S"),
                "th_price": order.amount_total,
                "th_utm_source": order.th_utm_source or "",
                "th_affiliate_code": order.th_utm_source or "",
                "th_utm_medium": order.th_utm_medium or "",
                "th_utm_campaign": order.th_utm_campaign or "",
                "th_order_id": order.id,
                "th_product_ids": products,
                "module": order.th_sale_order,
                "origin": order.origin or "",
                "company_code": order.company_id.name or "",
                "th_opportunity_code": (
                    order.th_opportunity_name
                    if order.th_sale_order == 'crm'
                    else order.th_apm_lead_name
                )
            }]

            try:
                th_api = self.env['th.api.server'].search(
                    [('state', '=', 'deploy'), ('th_type', '=', 'aff')],
                    limit=1, order='id desc'
                )

                if not th_api:
                    self._log_api(
                        'error',
                        "Không tìm thấy cấu hình API server đang hoạt động.",
                        request_data,
                        '_sync_affiliate_order'
                    )
                    continue

                response = requests.post(
                    f"{th_api.th_url_api}{th_api.th_api_root}/api/order-affiliate",
                    headers={
                        "api-key": th_api.th_api_key,
                        "username": th_api.th_user_api,
                        "Content-Type": "application/json"
                    },
                    json=request_data,
                    timeout=10
                )

                if response.status_code == 200:
                    created = response.json().get('data', {}).get('created', [])
                    for item in created:
                        if item.get('order_sam_id') == str(order.id):
                            order.with_context(skip_aff_sync=True).write({
                                'th_api_aff_order_id': item.get('order_aff_id')
                            })

                    self._log_api('success', response.text, request_data, '_sync_affiliate_order')
                else:
                    self._log_api('error', response.text, request_data, '_sync_affiliate_order')

            except Exception as e:
                _logger.exception(
                    "Affiliate sync exception | SO: %s | Error: %s",
                    order.name, str(e)
                )

    def _sync_affiliate_order_status(self):
        for order in self:
            try:
                th_api = self.env['th.api.server'].search(
                    [('state', '=', 'deploy'), ('th_type', '=', 'aff')],
                    limit=1, order='id desc'
                )
                if not th_api:
                    continue

                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/update-status-order"

                headers = {
                    "api-key": th_api.th_api_key,
                    "username": th_api.th_user_api,
                    "Content-Type": "application/json"
                }

                payload = {
                    "th_order_id": order.id,
                    "th_state_vmc": order.th_status
                }

                response = requests.put(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=10
                )

                if response.status_code == 200:
                    self._log_api(
                        'success',
                        response.text,
                        payload,
                        '_sync_affiliate_order_status'
                    )
                else:
                    self._log_api(
                        'error',
                        response.text,
                        payload,
                        '_sync_affiliate_order_status'
                    )

            except Exception as e:
                self._log_api(
                    'error',
                    str(e),
                    payload,
                    '_sync_affiliate_order_status'
                )
                _logger.exception(
                    "Affiliate status sync failed | SO: %s | Error: %s",
                    order.name, str(e)
                )