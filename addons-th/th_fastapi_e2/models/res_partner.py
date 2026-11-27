from odoo import fields, models, api, _, exceptions
import requests


class ResPartner(models.Model):
    _inherit = 'res.partner'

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
        res = super().write(values)
        for rec in self:
            if rec.th_lead_apm_count > 0 and not self._context.get('th_test_import'):
                if any(f in values and values[f] for f in ['name', 'th_birthday', 'phone', 'email', 'th_class_name', 'th_cohort_code', 'th_student_code', 'th_institution']):
                    rec.th_update_partners()
            if rec.th_partner_type:
                if any(f in values and values[f] for f in
                       ['name', 'phone', 'email', 'th_degree', 'th_description', 'th_product_category_ids', 'th_partner_type']):
                    rec.th_update_thc_partner()
        return res

    def th_update_partners(self):
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        data = {
            "name": self.name,
            "phone": self.phone,
            "crm_code": self.th_customer_code,
            "email": self.email,
            "dob": self.th_birthday.isoformat() if self.th_birthday else None
        }
        if self.th_class_name:
            data['th_class_name'] = self.th_class_name
        if self.th_cohort_code:
            data['th_cohort_code'] = self.th_cohort_code
        if self.th_student_code:
            data['student_code'] = self.th_student_code
        if self.th_institution:
            data['institution'] = self.th_institution
        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'th_sync_update_partner')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api.rstrip('/')}{th_api.th_api_root}/user"

        try:
            response = requests.post(url, json=data, headers=headers)
            response_data = {}
            try:
                response_data = response.json()
            except ValueError:
                pass

            if response.status_code == 200:
                msg = "✅ Sửa thông tin khách hàng thành công!"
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
                self._log_api('success', msg, data, 'th_sync_update_partner')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'th_sync_update_partner')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'th_sync_update_partner')
            return {"status_code": 500, "message": msg}

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        for rec in res:
            if rec.th_partner_type:
                rec.th_create_thc_partner()
        return res

    def unlink(self):
        for rec in self:
            if rec.th_partner_type:
                rec.th_delete_thc_partner()
        return super().unlink()

    def th_create_thc_partner(self):
        """
        Tạo thông tin giảng viên/nhà cung cấp trên hệ thống E2.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, self.name, 'th_create_thc_partner')
            return {"status_code": 500, "message": msg}

        data = {
            "name": self.name,
            "phone": self.phone if self.phone else "",
            "email": self.email if self.email else "",
            "description_partner": self.th_description if self.th_description else "",
            "degree": self.th_degree if self.th_degree else "",
            "category_sambala_ids": self.th_product_category_ids.ids if self.th_product_category_ids else [],
            "partner_type": self.th_partner_type,
            "thc_partner_sambala_id": self.id
        }

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api.rstrip('/')}{th_api.th_api_root}/thc_partner"

        try:
            response = requests.post(url, json=data, headers=headers)
            response_data = {}
            try:
                response_data = response.json()
            except ValueError:
                pass

            if response.status_code == 200:
                msg = "✅ Tạo giảng viên/nhà cung cấp thành công!"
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
                self._log_api('success', msg, data, 'th_create_thc_partner')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'th_create_thc_partner')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'th_create_thc_partner')
            return {"status_code": 500, "message": msg}

    def th_update_thc_partner(self):
        """
        Cập nhật thông tin giảng viên/nhà cung cấp trên hệ thống E2.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, self.name, 'th_update_thc_partner')
            return {"status_code": 500, "message": msg}

        data = {
            "name": self.name,
            "phone": self.phone if self.phone else "",
            "email": self.email if self.email else "",
            "description_partner": self.th_description if self.th_description else "",
            "degree": self.th_degree if self.th_degree else "",
            "category_sambala_ids": self.th_product_category_ids.ids if self.th_product_category_ids else [],
            "partner_type": self.th_partner_type,
            "thc_partner_sambala_id": self.id
        }

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api.rstrip('/')}{th_api.th_api_root}/thc_partner/{self.id}"

        try:
            response = requests.put(url, json=data, headers=headers)
            response_data = {}
            try:
                response_data = response.json()
            except ValueError:
                pass

            if response.status_code == 200:
                msg = "✅ Cập nhật giảng viên/nhà cung cấp thành công!"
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
                self._log_api('success', msg, data, 'th_update_thc_partner')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'th_update_thc_partner')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'th_update_thc_partner')
            return {"status_code": 500, "message": msg}

    def th_delete_thc_partner(self):
        """
        Xóa thông tin giảng viên/nhà cung cấp trên hệ thống E2.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, self.name, 'th_delete_thc_partner')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api.rstrip('/')}{th_api.th_api_root}/thc_partner/{self.id}"

        try:
            response = requests.delete(url, headers=headers)
            response_data = {}
            try:
                response_data = response.json()
            except ValueError:
                pass

            if response.status_code == 200:
                msg = "✅ Xóa giảng viên/nhà cung cấp thành công!"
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
                self._log_api('success', msg, self.name, 'th_delete_thc_partner')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, self.name, 'th_delete_thc_partner')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, self.name, 'th_delete_thc_partner')
            return {"status_code": 500, "message": msg}
