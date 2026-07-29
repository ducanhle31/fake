from odoo import fields, models, api
import requests

class ThApmCompany(models.Model):
    _inherit = 'th.apm.company'

    th_company_2e_id = fields.Integer(string='ID đơn vị 2e')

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
        rec = super(ThApmCompany, self).create(values)

        for res in rec:
            if not self._context.get('th_test_import', False):
                data = {
                    'name': res.name,
                    'company_code': res.th_company_code,
                    'free_company': res.th_is_original_company
                }
                res.create_company(data)
        return rec

    def write(self, vals):
        old_data = { rec.id: rec.th_company_code for rec in self }
        res = super().write(vals)
        for rec in self:
            if not self._context.get('th_test_import') and  not self._context.get('th_sync') and rec.th_company_2e_id:
                company_code_old = old_data[rec.id]
                data = {
                    'name': rec.name,
                    'company_code': rec.th_company_code,
                    'company_code_old': company_code_old,
                    'free_company': rec.th_is_original_company
                }
                rec.update_company(data, company_code_old)

        return res

    def unlink(self):
        for rec in self:
            try:
                if rec.th_company_2e_id:
                    rec.delete_company(rec.th_company_code)
            except Exception as e:
                self.env['th.log.api'].create({
                    'state': 'error',
                    'th_model': self._name,
                    'th_description': str(e),
                    'th_record_id': rec.id,
                    'th_function_call': 'unlink',
                    'is_log_fast_api': True,
                })
        return super().unlink()

    def create_company(self, data):
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'create_company')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/company"

        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                if response_data.get('company_e2_id'):
                    self.with_context(th_sync=True).write({
                        'th_company_2e_id': response_data.get('company_e2_id')
                    })
                self._log_api('success', 'Tạo đơn vị thành công', data, 'create_company')
            else:
                self._log_api('error', str(response_data), data, 'create_company')

        except requests.exceptions.RequestException as e:
            self._log_api('error', str(e), data, 'create_company')

    def update_company(self, data, company_code_old):
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'update_company')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/company/{company_code_old}"

        try:
            response = requests.put(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                self._log_api('success', 'Cập nhật đơn vị thành công', data, 'update_company')
            else:
                self._log_api('error', str(response_data), data, 'update_company')

        except requests.exceptions.RequestException as e:
            self._log_api('error', str(e), data, 'update_company')

    def delete_company(self, company_code):
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, company_code, 'delete_company')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/company/{company_code}"

        try:
            response = requests.delete(url, headers=headers)

            if response.status_code == 200:
                self._log_api('success', 'Xóa đơn vị thành công', company_code, 'delete_company')
            else:
                self._log_api('error', response.text, company_code, 'delete_company')

        except requests.exceptions.RequestException as e:
            self._log_api('error', str(e), company_code, 'delete_company')
