from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
import requests


class ThOwnershipUnit(models.Model):
    _inherit = "th.ownership.unit"
    _description = "Đơn vị sở hữu"

    def _log_api(self, state, description, input_data, function_name):
        self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': str(input_data),
            'th_function_call': function_name,
            'is_log_fast_api': True,
        })


    @api.model
    def create(self, values):
        rec = super(ThOwnershipUnit, self).create(values)
        for res in rec:
            if not self._context.get('th_test_import', False):
                data = {
                    "name": rec.name,
                    "th_description": rec.th_description,
                    "th_partner_id": None,
                    "color": rec.color,
                    "th_code": rec.th_code,
                    "th_own_samp_id": rec.id,
                    "th_is_sync": 'true',
                    "th_user_ids": []
                }
                res.create_ownership_unit(data)
        return rec

    def write(self, values):
        # Add code here
        rec = super(ThOwnershipUnit, self).write(values)
        for res in self:
            data = {
                "name": res.name,
                "th_description": res.th_description,
                "th_partner_id": None,
                "color": res.color,
                "th_code": res.th_code,
                "th_own_samp_id": res.id,
                "th_is_sync": 'true',
                "th_user_ids": []
            }
        if not self._context.get('th_test_import', False):
            res.update_ownership_unit(data, res.id)
        return rec
    def unlink(self):
        for rec in self:
            self.delete_ownership_unit(rec.id)
            return super(ThOwnershipUnit, self).unlink()    

    def create_ownership_unit(self, data):
        """
        Tạo xuất xứ đến hệ thống form thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'create_ownership_unit')
            return {"status_code": 500, "message": msg}

        headers = {
            "Authorization": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/ownership-unit"
        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Tạo đơn vị sở hữu sang hệ thống form thành công!"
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
                self._log_api('success', msg, data, 'create_ownership_unit')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'create_ownership_unit')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'create_ownership_unit')
            return {"status_code": 500, "message": msg}

    def update_ownership_unit(self, data, ownership_unit_id):
        """
        Cập nhật xuất xứ trên hệ thống 2e thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )
        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'update_ownership_unit')
            return {"status_code": 500, "message": msg}
        headers = {
            "Authorization": th_api.th_api_key,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/ownership-unit/{ownership_unit_id}"
        try:
            response = requests.put(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Sửa đơn vị sở hữu thành công!"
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
                self._log_api('success', msg, data, 'update_ownership_unit')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'update_ownership_unit')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'update_cohort')
            return {"status_code": 500, "message": msg}

    def delete_ownership_unit(self, ownership_unit_id):
        """
        Xóa đơn vị sở hữu trên hệ thống form thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, ownership_unit_id, 'delete_cohort')
            return {"status_code": 500, "message": msg}

        headers = {
            "Authorization": th_api.th_api_key,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/ownership-unit/{ownership_unit_id}"
        try:
            response = requests.delete(url, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Xóa đơn vị sở hữu trên hệ thống form thành công!"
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
                self._log_api('success', msg, ownership_unit_id, 'delete_ownership_unit')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, ownership_unit_id, 'delete_ownership_unit')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, ownership_unit_id, 'delete_ownership_unit')
            return {"status_code": 500, "message": msg}