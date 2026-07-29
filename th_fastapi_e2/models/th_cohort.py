from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
import requests
from datetime import datetime
import json


class ThCohort(models.Model):
    _inherit = 'th.cohort'
    th_cohort_2e_id = fields.Integer(string='ID khóa tuyển sinh 2e')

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
        rec = super(ThCohort, self).create(values)
        for res in rec:
            if not self._context.get('th_test_import', False):
                if res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vstep').id:
                    type_cohort = "vstep"
                elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_ielts').id:
                    type_cohort = "eielts"
                elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_hsk').id:
                    type_cohort = "hsk"
                elif res.th_origin_id.id == self.env.ref('th_apm_jlpt.th_origin_jlpt').id:
                    type_cohort = "ejlpt"
                else:
                    type_cohort = "unknown"
                data = {
                    "name": res.name,
                    "cohort_code": res.th_cohort_code,
                    "cohort_sambala_id": res.id,
                    "cohort_status": res.th_cohort_status,
                    "time_start": res.th_start_date.strftime("%Y-%m-%d"),
                    "type_cohort": type_cohort
                }
                res.create_cohort(data)
        return rec

    def write(self, values):
        # Add code here
        rec = super(ThCohort, self).write(values)
        for res in self:
            if not self._context.get('th_test_import', False):
                if res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vstep').id:
                    type_cohort = "vstep"
                elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_ielts').id:
                    type_cohort = "eielts"
                elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_hsk').id:
                    type_cohort = "hsk"
                elif res.th_origin_id.id == self.env.ref('th_apm_jlpt.th_origin_jlpt').id:
                    type_cohort = "ejlpt"
                else:
                    type_cohort = "unknown"
                data = {
                    "name": res.name,
                    "cohort_code": res.th_cohort_code,
                    "cohort_sambala_id": res.id,
                    "cohort_status": res.th_cohort_status,
                    "time_start": res.th_start_date.strftime("%Y-%m-%d"),
                    "type_cohort": type_cohort
                }
                if res.th_cohort_2e_id and not self._context.get('th_test_import', False):
                    res.update_cohort(data, res.id)
        return rec
    def unlink(self):
        """
        Gọi API xóa sản phẩm trên hệ thống 2E trước khi xóa trong Odoo.
        """
        for rec in self:
            try:
                if rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vstep').id:
                    type_cohort = "vstep"
                elif rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_ielts').id:
                    type_cohort = "eielts"
                elif rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_hsk').id:
                    type_cohort = "hsk"
                elif rec.th_origin_id.id == self.env.ref('th_apm_jlpt.th_origin_jlpt').id:
                    type_cohort = "ejlpt"
                else:
                    type_cohort = "unknown"
                if rec.th_cohort_2e_id:
                    self.delete_cohort(type_cohort, rec.id)
            except Exception as e:
                self.env['th.log.api'].create({
                    'state': 'error',
                    'th_model': self._name,
                    'th_description': str(e),
                    'th_record_id': rec.id,
                    'th_function_call': 'unlink',
                    'is_log_fast_api': True,
                })
        return super(ThCohort, self).unlink()
            
    def create_cohort(self, data):
        """
        Gửi thông tin khóa tuyển sinh đến hệ thống 2e thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'create_cohort')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/cohort"
        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                self.with_context(th_sync=True).write({
                    'th_cohort_2e_id': response_data.get('cohort_e2_id')
                })
                msg = "✅ Tạo khóa tuyển sinh thành công!"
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
                self._log_api('success', msg, data, 'create_cohort')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'create_cohort')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'create_cohort')
            return {"status_code": 500, "message": msg}
    def update_cohort(self, data, cohort_sambala_id):
        """
        Cập nhật danh mục sản phẩm trên hệ thống 2e thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'update_cohort')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/cohort/{cohort_sambala_id}"
        try:
            response = requests.put(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Sửa khóa tuyển sinh thành công!"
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
                self._log_api('success', msg, data, 'update_cohort')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'update_cohort')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'update_cohort')
            return {"status_code": 500, "message": msg}

    def delete_cohort(self, type_cohort, cohort_sambala_id):
        """
        Xóa danh mục sản phẩm trên hệ thống 2e thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )
        input_data = {
            "type_cohort": type_cohort,
            "cohort_sambala_id": cohort_sambala_id,
        }

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, input_data, 'delete_cohort')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/cohort/{type_cohort}/{cohort_sambala_id}"
        try:
            response = requests.delete(url, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Xóa danh mục sản phẩm thành công!"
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
                self._log_api('success', msg, input_data, 'delete_cohort')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, input_data, 'delete_cohort')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, input_data, 'delete_cohort')
            return {"status_code": 500, "message": msg}