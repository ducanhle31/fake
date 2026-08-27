from odoo.exceptions import UserError
import requests

# Đồng bộ 1 chiều SamP to B2B

class THSyncHelper:
    @staticmethod
    def sync_to_b2b(env, root_path, endpoint, method, data=None, record_id=None):
        th_api = env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1,
                                             order='id desc')
        if not th_api:
            raise UserError("No active API server configuration found for 'samp'.")

        headers = {
            "api-key": th_api.th_api_key or "",
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{root_path}/api/v1/{endpoint}/{record_id or ''}"
        try:
            response = requests.request(method=method, url=url, json=data, headers=headers)
            response.raise_for_status()
            if response.status_code in [200, 201]:
                action_method_dict = {
                    'POST': 'tạo',
                    'PUT': 'sửa',
                    'DELETE': 'xóa',
                }
                msg = f"Đã đồng bộ {action_method_dict[method]} {endpoint} sang hệ thống B2B"
                env['bus.bus']._sendone(
                    env.user.partner_id,
                    "simple_notification",
                    {
                        "title": "Thông báo",
                        "message": msg,
                        "sticky": False,
                        "warning": False
                    }
                )
            return response.json()
        except requests.HTTPError as e:
            try:
                error_content = response.json()
            except ValueError:
                error_content = "No response content"
            raise UserError(f"Failed to sync: {e}, Details: {error_content}")