from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
import requests
import json


class ThCohortClass(models.Model):
    _inherit = 'th.cohort.class'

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
        # Kiểm tra nếu có thay đổi th_class_code
        old_class_code = None
        if 'th_class_code' in values:

            old_class_code = self.th_class_code
            new_class_code = values['th_class_code']

            # Gửi request cập nhật mã lớp
            if not self._context.get('th_test_import', False):
                for rec in self:
                    if rec.th_cohort_id.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vstep').id:
                        type = "vstep"
                    elif rec.th_cohort_id.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_ielts').id:
                        type = "eielts"
                    elif rec.th_cohort_id.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_hsk').id:
                        type = "hsk"
                    elif rec.th_cohort_id.th_origin_id.id == self.env.ref('th_apm_jlpt.th_origin_jlpt').id:
                        type = "ejlpt"
                    else:
                        type = "unknown"
                    if old_class_code != new_class_code:
                        data = {
                            "old_class_code": old_class_code,
                            "new_class_code": new_class_code,
                            "type": type
                        }
                        rec.change_class_code(data, rec.id)

        rec = super(ThCohortClass, self).write(values)
        return rec


    def change_class_code(self, data, class_sambala_id):
        """
        Cập nhật mã lớp học trên hệ thống 2e thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'change_class_code')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/cohort/change_class_code"
        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Cập nhật mã lớp học thành công!"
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
                self._log_api('success', msg, data, 'change_class_code')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'change_class_code')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'change_class_code')
            return {"status_code": 500, "message": msg}

