from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
import requests


class ThOrigin(models.Model):
    _inherit = "th.origin"
    _description = "xuất sứ"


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
        records = super(ThOrigin,self).create(values)
        if not self._context.get('th_test_import'):
            for rec in records:
                data = {
                    "th_origin_samp_id": rec.id,
                    "name": rec.name,
                    "th_code": rec.th_code,
                    "th_description": rec.th_description,
                    "th_address": rec.th_address,
                    "color": rec.color,
                    "active": 'true',
                    "th_api_state": rec.th_api_state,
                    "th_module_names": rec.th_module_ids.mapped('name'),
                    "aff_warehouse_id": rec.aff_warehouse_id,
                    "th_university_major_ids": [
                        {
                            "th_major_samp_id": major.th_major_id.id,
                            "th_origin_samp_id": rec.id,
                            "th_major_code_university": major.th_major_code_university
                        }
                        for major in rec.th_university_major_ids
                    ]
                }
                rec.create_origin_form(data)
        return records


    def write(self, values):
        # Add code here
        rec = super(ThOrigin, self).write(values)
        for res in self:
            data = {
                "th_origin_samp_id": res.id,
                "name": res.name,
                "th_code": res.th_code,
                "th_description": res.th_description,
                "th_address": res.th_address,
                "color": res.color,
                "active": 'true',
                "th_api_state": res.th_api_state,
                "th_module_names":  res.th_module_ids.mapped('name'),
                "aff_warehouse_id": res.aff_warehouse_id,
                "th_university_major_ids": [
                    {
                        "th_major_samp_id": major.th_major_id.id,
                        "th_origin_samp_id": res.id,
                        "th_major_code_university": major.th_major_code_university
                    }
                    for major in res.th_university_major_ids
                ]
            }
        if not self._context.get('th_test_import', False):
            res.update_origin_form(data, res.id)
        return rec


    def unlink(self):
        for rec in self:
            self.delete_origin_form(rec.id)


    def create_origin_form(self, data):
        """
        Tạo xuất sứ đến hệ thống form thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'create_origin_form')
            return {"status_code": 500, "message": msg}

        headers = {
            "Authorization": th_api.th_api_key,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/origin"
        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Tạo xuất xứ sang hệ thống form thành công!"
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
                self._log_api('success', msg, data, 'create_origin_form')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'create_origin_form')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'create_origin_form')
            return {"status_code": 500, "message": msg}


    def update_origin_form(self, data, origin_id):
        """
        Cập nhật xuất xứ trên hệ thống Form thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )
        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'update_major')
            return {"status_code": 500, "message": msg}
        headers = {
            "Authorization": th_api.th_api_key,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/origin/{origin_id}"
        try:
            response = requests.put(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Sửa xuất thành công!"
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
                self._log_api('success', msg, data, 'update_origin_form')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'update_origin_form')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'update_cohort')
            return {"status_code": 500, "message": msg}


    def delete_origin_form(self, origin_id):
        """
        Xóa xuất xứ trên hệ thống form thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, origin_id, 'delete_origin_form')
            return {"status_code": 500, "message": msg}

        headers = {
            "Authorization": th_api.th_api_key,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/origin/{origin_id}"
        try:
            response = requests.delete(url, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Xóa xuất xứ trên hệ thống form thành công!"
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
                self._log_api('success', msg, origin_id, 'delete_origin_form')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, origin_id, 'delete_origin_form')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, origin_id, 'delete_origin_form')
            return {"status_code": 500, "message": msg}
