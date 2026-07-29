# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
import requests


class ThChangeTicket(models.Model):
    _inherit = 'th.change.ticket'

    def _log_api(self, state, description, input_data, function_name):
        self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': str(input_data),
            'th_function_call': function_name,
            'is_log_fast_api': True,
        })

    def write(self, values):
        """Override write để đồng bộ trạng thái sang E2 khi th_state thay đổi"""
        # Lấy trạng thái cũ trước khi write
        old_states = {rec.id: rec.th_state for rec in self}

        res = super().write(values)

        # Chỉ đồng bộ khi th_state thực sự thay đổi
        if 'th_state' in values:
            for ticket in self:
                if old_states.get(ticket.id) != ticket.th_state and not self._context.get('th_test_import', False):
                    ticket.th_update_change_ticket()

        return res

    def th_update_change_ticket(self):
        """
        Cập nhật trạng thái phiếu đổi hàng sang hệ thống 2e.
        """
        self.ensure_one()

        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, {}, 'th_update_change_ticket')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api.rstrip('/')}{th_api.th_api_root}/order/refund"

        data = {
            "order_sambala_id": self.sale_order_id.id,
            "refund_code": self.th_refund_code,
            "state": self.th_state,
        }
        try:
            response = requests.post(url, json=data, headers=headers)
            response_data = {}
            try:
                response_data = response.json()
            except ValueError:
                pass

            if response.status_code == 200:
                msg = "✅ Cập nhật thông tin trạng thái thành công!"
                self.env['bus.bus']._sendone(
                    self.env.user.partner_id,
                    "simple_notification",
                    {
                        "title": "Thông báo",
                        "message": msg,
                        "sticky": False,
                        "warning": False
                    }
                )
                self._log_api('success', msg, data, 'th_update_change_ticket')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'th_update_change_ticket')
                return {"status_code": response.status_code, "message": msg}

        except Exception as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'th_update_change_ticket')
            return {"status_code": 500, "message": msg}
