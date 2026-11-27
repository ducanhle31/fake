from odoo import api, fields, models, _
from xml.etree import ElementTree as etree
from odoo.exceptions import ValidationError, UserError
from datetime import datetime
import requests
import json

class LoyaltyProgram(models.Model):
    _inherit = 'loyalty.program'
    _description = "Mã giảm giá"

    def _log_api(self, state, description, input_data, function_name):
        self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': str(input_data),
            'th_function_call': function_name,
            'is_log_fast_api': True,
        })

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        if not self._context.get('th_test_import'):
            for item in res:
                data_to_send = item._prepare_loyalty_data()
                item.th_create_loyalty(data_to_send)
        return res

    def th_create_loyalty(self, data):
        """
        Hàm tạo chương trình loyalty trên hệ thống 2E thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'th_create_loyalty')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/loyalty_program"

        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                self.with_context(th_sync=True).write({
                    'th_2e_discount_loyalty_id': response_data.get('loyalty_program_e2_id')
                })
                msg = "✅ Tạo chương trình loyalty thành công!"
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
                self._log_api('success', msg, data, 'th_create_loyalty')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'th_create_loyalty')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'th_create_loyalty')
            return {"status_code": 500, "message": msg}

    def write(self, vals):
        res = super().write(vals)
        real_records = self.filtered(lambda r: isinstance(r.id, int))
        if not real_records:
            return res
        records_need_sync = real_records.filtered(
            lambda r: (
                    r.th_2e_discount_loyalty_id
                    and not self.env.context.get('th_test_import')
                    and not self.env.context.get('th_from_child')
            )
        )
        if not records_need_sync:
            return res
        def _sync_after_commit():
            for rec in records_need_sync:
                rec.with_context(th_from_child=True).th_update_loyalty()
        self.env.cr.postcommit.add(_sync_after_commit)
        return res


    def _prepare_loyalty_data(self):
        self.ensure_one()

        # Chuẩn bị dữ liệu order_type cho các dòng sản phẩm: vmc, vstep, eielts, hsk
        if self.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vmc').id:
            type_product = "vmc"
        elif self.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vstep').id:
            type_product = "vstep"
        elif self.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_ielts').id:
            type_product = "eielts"
        elif self.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_hsk').id:
            type_product = "hsk"
        elif self.th_origin_id.id == self.env.ref('th_apm_jlpt.th_origin_jlpt').id:
            type_product = "ejlpt"
        else:
            type_product = "unknown"
        # Lấy data loyalty rule
        loyal_rule = [{
            "rule_sambala_id": rule.id,
            "product_category_sambala_id": rule.product_category_id.id,
            "product_sambala_ids": rule.product_ids.mapped("default_code"),
            "minimum_qty": rule.minimum_qty,
            "minimum_amount": rule.minimum_amount,
            "product_domain": rule.product_domain,
            "reward_point_mode": rule.reward_point_mode,
            "mode": rule.mode,
            "code": rule.code or "",
            "reward_point_split": rule.reward_point_split,
            "reward_point_amount": rule.reward_point_amount
        } for rule in self.rule_ids]

        # Lấy data loyalty rewards
        loyal_reward = [{
            "reward_sambala_id": reward.id,
            "condition_des": reward.condition_des,
            "reward_type": reward.reward_type,
            "discount_mode": reward.discount_mode,
            "discount": reward.discount,
            "discount_max_amount": reward.discount_max_amount,
            "discount_applicability": reward.discount_applicability,
            "discount_product_domain": reward.discount_product_domain,
            "reward_product_id": reward.reward_product_id.default_code if reward.reward_product_id.default_code else None,
            "required_points": reward.required_points,
            "description": reward.description,
            "reward_product_category": reward.reward_product_category.id if reward.reward_product_category else 0,
            "reward_product_qty": reward.reward_product_qty if reward.reward_product_qty else 0,
            "discount_product_category_id":reward.discount_product_category_id.id if reward.discount_product_category_id else 0 ,
            "discount_product_ids": [c for c in (reward.discount_product_ids.mapped("default_code")) if
                                     c] if reward.discount_product_ids else []
        } for reward in self.reward_ids]

        data = {
            "loyal_sambala_id": self.id,
            "type_product": type_product,
            "name": self.name,
            "program_type": self.program_type,
            "sale_ok": self.sale_ok,
            "trigger": self.trigger,
            "limit_usage": self.limit_usage,
            "is_preorder": self.is_preorder,
            "max_usage": self.max_usage,
            "ecommerce_ok": self.ecommerce_ok,
            "loyalty_rewards": loyal_reward,
            "loyalty_rules": loyal_rule,
            "active": self.active,
        }
        if self.date_to:
            data["date_to"] = self.date_to.strftime("%Y-%m-%d")
        if self.start_date:
            data["start_date"] = self.start_date.strftime("%Y-%m-%d %H:%M:%S")
        if self.thc_date_to:
            data["thc_date_to"] = self.thc_date_to.strftime("%Y-%m-%d %H:%M:%S")

        return data

    def th_update_loyalty(self):
        """Hàm cập nhật chương trình loyalty trên hệ thống 2E thông qua API."""
        for item in self:
            data = item._prepare_loyalty_data()

            th_api = self.env['th.api.server'].search(
                [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
                limit=1, order='id desc'
            )
            if not th_api:
                msg = "Không tìm thấy cấu hình API server đang hoạt động."
                item._log_api('error', msg, data, 'th_update_loyalty')
                return {"status_code": 500, "message": msg}

            headers = {
                "api-key": th_api.th_api_key,
                "username": th_api.th_user_api,
                "Content-Type": "application/json"
            }
            url = f"{th_api.th_url_api}{th_api.th_api_root}/loyalty_program/{item.id}"

            try:
                response = requests.put(url, json=data, headers=headers)
                try:
                    response_data = response.json()
                except ValueError:
                    response_data = {}

                if response.status_code == 200:
                    msg = "✅ Cập nhật chương trình loyalty thành công!"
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
                    item._log_api('success', msg, data, 'th_update_loyalty')
                else:
                    msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                    item._log_api('error', msg, data, 'th_update_loyalty')
                    return {"status_code": response.status_code, "message": msg}
            except requests.exceptions.RequestException as e:
                msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
                item._log_api('error', msg, data, 'th_update_loyalty')
                return {"status_code": 500, "message": msg}

    def unlink(self):
        """
        Gọi API xóa chường trình khuyến mãi trên hệ thống 2E trước khi xóa trong Odoo.
        """

        # Gọi API xóa trước khi thực hiện unlink()
        for sambala_id in self:
            if sambala_id:  # Chỉ gọi API nếu có sambala_id hợp lệ
                self.delete_update_loyalty(sambala_id.id)
        # Xóa bản ghi trong Odoo
        return super().unlink()

    def delete_update_loyalty(self, loyalty_id):
        """
        Gọi API để xóa chương trình loyalty trên hệ thống 2E.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, loyalty_id, 'delete_update_loyalty')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/loyalty_program/{loyalty_id}"

        try:
            response = requests.delete(url, headers=headers)

            if response.status_code == 200:
                msg = f"✅ Xóa chương trình loyalty (ID: {loyalty_id}) thành công!"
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
                self._log_api('success', msg, loyalty_id, 'delete_update_loyalty')
            else:
                response_data = response.json()
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, loyalty_id, 'delete_update_loyalty')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, loyalty_id, 'delete_update_loyalty')
            return {"status_code": 500, "message": msg}
