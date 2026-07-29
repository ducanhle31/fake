from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
import requests


class ThMajor(models.Model):
    _inherit = "th.major"
    _description = "Ngành học"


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
        rec = super(ThMajor, self).create(values)
        for res in rec:
            if not self._context.get('th_test_import', False):
                data = {
                    "name": rec.name,
                    "th_description": rec.th_description,
                    "th_major_code_aum": rec.th_major_code_aum,
                    "th_major_samp_id": rec.id
                }
                res.create_major(data)
        return rec


    def write(self, values):
        # Add code here
        rec = super(ThMajor, self).write(values)
        for res in self:
            data = {
                "name": res.name,
                "th_description": res.th_description,
                "th_major_code_aum": res.th_major_code_aum,
                "th_major_samp_id": res.id
            }
        if not self._context.get('th_test_import', False):
            res.update_major(data, res.id)
        return rec


    def unlink(self):
        for rec in self:
            self.delete_major(rec.id)
        return super(ThMajor, self).unlink()


    def create_major(self, data):
        """
        Tạo ngành đến hệ thống form thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'create_major')
            return {"status_code": 500, "message": msg}

        headers = {
            "Authorization": th_api.th_api_key,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/major"
        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Tạo ngành sang hệ thống form thành công!"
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
                self._log_api('success', msg, data, 'create_major')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'create_major')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'create_major')
            return {"status_code": 500, "message": msg}


    def update_major(self, data, major_id):
        """
        Cập nhật ngành học trên hệ thống Form thông qua API.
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

        url = f"{th_api.th_url_api}{th_api.th_api_root}/major/{major_id}"
        try:
            response = requests.put(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Sửa ngành thành công!"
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
                self._log_api('success', msg, data, 'update_major')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'update_major')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'update_cohort')
            return {"status_code": 500, "message": msg}


    def delete_major(self, major_id):
        """
        Xóa ngành học trên hệ thống form thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, major_id, 'delete_major')
            return {"status_code": 500, "message": msg}

        headers = {
            "Authorization": th_api.th_api_key,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/major/{major_id}"
        try:
            response = requests.delete(url, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Xóa ngành trên hệ thống form thành công!"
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
                self._log_api('success', msg, major_id, 'delete_major')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, major_id, 'delete_major')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, major_id, 'delete_major')
            return {"status_code": 500, "message": msg}
