import logging

import base64
from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
import requests
from datetime import datetime
import json

_logger = logging.getLogger(__name__)
class ProductTemplate(models.Model):
    _inherit = 'product.template'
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
        """
         cập nhật sản phẩm trên hệ thống 2E khi có thay đổi.
        """
        rec = super(ProductTemplate, self).write(values)
        for res in self:
            preorder_value = None
            if res.preorder:
                if isinstance(res.preorder, datetime):
                    preorder_value = res.preorder.strftime("%m/%d/%Y %H:%M:%S")

            # Chuẩn bị dữ liệu order_type cho các dòng sản phẩm: vmc, vstep, eielts, hsk
            if res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vmc').id:
                product_type = "vmc"
            elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vstep').id:
                product_type = "vstep"
            elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_ielts').id:
                product_type = "eielts"
            elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_hsk').id:
                product_type = "hsk"
            elif res.th_origin_id.id == self.env.ref('th_apm_jlpt.th_origin_jlpt').id:
                product_type = "ejlpt"
            else:
                product_type = "unknown"
                # Xử lý image - encode sang base64
            image_data = None
            if res.image_1920:
                try:
                    image_data = base64.b64encode(res.image_1920).decode('utf-8')
                except Exception as e:
                    self._log_api('warning', f"Không thể encode image: {str(e)}", res.name,
                                  'write_product_template')
            data = {
                "categ_sambala_id": res.categ_id.id if res.categ_id else None,
                "product_sambala_id": res.id,
                "type": res.type,
                "default_code": res.default_code if res.default_code else "",
                "description": res.description or "",
                "name": res.name,
                "course_display_name": res.th_marketing_display_name or "",
                "list_price": res.list_price or 0,
                "sale_ok": res.sale_ok,
                "purchase_ok": res.purchase_ok,
                "state": "no_public",
                "preorder": preorder_value if preorder_value else "",
                "is_approved": True,
                "active": res.active,
                # "type_category": res.categ_id.name if res.categ_id else "default",
                "product_type": product_type,
                "product_pro_sambala_id": res.product_variant_id.id if res.product_variant_id else None,
                "thc_ome_type": "course",
                "thc_partner_sambala_id": res.th_partner_id.id,
            }
            # Thêm image nếu có
            if image_data:
                data["image"] = image_data
            if product_type in ['vstep', 'eielts', 'hsk', 'ejlpt']:
                # Thêm slot & stage nếu là sản phẩm vstep, ielts, hsk, ejlpt
                data.update({
                    "introductory_course_ids": res.th_introductory_courses_ids.ids if res.th_introductory_courses_ids else [],
                    "is_entrance_test": True if res.th_type_product_vstep == "test" else False,
                    "is_combo": True if res.th_type_product_vstep in ("combo", "test", "combo_service") else False,
                    "combo_type": res.th_type_product_vstep if getattr(res, 'th_type_product_vstep', None) == "combo_service" else "",
                    "company_code_ids": res.th_apm_company_ids.mapped("th_company_code") if 'th_apm_company_ids' in res._fields else []
                })
                if res.th_study_time:
                    data.update({
                        "study_time": res.th_study_time
                    })

                if res.th_slot_vstep_ids:
                    data["slot"] = [
                        {
                            "slot_sambala_id": slot.id,
                            "name": slot.name,
                            "product_sambala_ids": slot.th_product_vstep_ids.ids
                        }
                        for slot in res.th_slot_vstep_ids
                    ]
                if res.th_stage_vstep_ids:
                    data["stage"] = [
                        {
                            "stage_sambala_id": stage.id,
                            "name": stage.name,
                            "slot_sambala_ids": stage.th_slot_ids.ids
                        }
                        for stage in res.th_stage_vstep_ids
                    ]

            if not self._context.get('th_test_import', False) and res.th_e2_product_temp_id and not self._context.get('th_sync', False):
                res.update_product_template(res.id, data)
            elif not self._context.get('th_test_import', False) and not res.th_e2_product_temp_id and res.default_code:
                res.create_product_template(data)

        return rec

    def create_product_template(self, data):
        """
        Hàm cập nhật tạo sản phẩm trên hệ thống 2e thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'create_product_template')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/product_template"

        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}
            data["image"] = True if data.get("image") else False  # Chỉ log có ảnh hay không để tránh log quá lớn
            if response.status_code == 200:
                self.with_context(th_sync=True).write({
                    'th_e2_product_temp_id': response_data.get('th_product_id')
                })

                product = self.env['product.product'].browse(self.product_variant_id.id)
                product.write({
                    'th_e2_product_pro_id': response_data.get('th_product_pro_id')
                })

                msg = "✅ Tạo sản phẩm thành công!"
                self.message_post(body=msg)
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
                self._log_api('success', msg, data, 'create_product_template')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'create_product_template')
                return {"status_code": response.status_code, "message": msg}

        except Exception as e:
            self.env.cr.rollback()
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            data["image"] = True if data.get("image") else False  # Chỉ log có ảnh hay không để tránh log quá lớn
            _logger.exception('%s', e)
            self._log_api('error', msg, data, 'create_product_template')
            return {"status_code": 500, "message": msg}

    def update_product_template(self, product_sambala_id, data):
        """
        Gửi yêu cầu API cập nhật thông tin sản phẩm trên hệ thống 2E theo `product_sambala_id`.
        """
        th_api = self.env['th.api.server'].search([
            ('state', '=', 'deploy'), ('th_type', '=', 'e2')
        ], limit=1, order='id desc')

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'update_product_template')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/product_template/{product_sambala_id}"

        try:
            response = requests.put(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}
            data["image"] = True if data.get("image") else False  # Chỉ log có ảnh hay không để tránh log quá lớn
            if response.status_code == 200:
                msg = f"✅ Cập nhật sản phẩm {product_sambala_id} thành công!"
                self.message_post(body=msg)
                self._log_api('success', msg, data, 'update_product_template')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'update_product_template')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            self.env.cr.rollback()
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            data["image"] = True if data.get("image") else False
            self._log_api('error', msg, data, 'update_product_template')
            return {"status_code": 500, "message": msg}

    def unlink(self):
        """
        Gọi API xóa sản phẩm trên hệ thống 2E trước khi xóa trong Odoo.
        """

        # Gọi API xóa trước khi thực hiện unlink()
        for sambala_id in self:
            if sambala_id:  # Chỉ gọi API nếu có product_sambala_id hợp lệ
                sambala_id.delete_product_template(sambala_id.id)

        # Xóa bản ghi trong Odoo
        return super().unlink()

    def delete_product_template(self, product_sambala_id):
        """
        Gửi yêu cầu API xóa sản phẩm theo `product_sambala_id` trên hệ thống 2E.
        """
        th_api = self.env['th.api.server'].search([
            ('state', '=', 'deploy'), ('th_type', '=', 'e2')
        ], limit=1, order='id desc')

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, product_sambala_id, 'delete_product_template')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/product_template/{product_sambala_id}"

        try:
            response = requests.delete(url, headers=headers)

            try:
                response_data = response.json()
            except ValueError:
                response_data = None

            if response.status_code == 200:
                msg = f"✅ Xóa sản phẩm {product_sambala_id} thành công!"
                self._log_api('success', msg, product_sambala_id, 'delete_product_template')
            else:
                error_message = response_data.get('message', 'Không rõ lỗi') if response_data else "Lỗi không xác định"
                msg = f"⚠️ Lỗi từ API: {error_message}"
                self._log_api('error', msg, product_sambala_id, 'delete_product_template')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            self.env.cr.rollback()
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, product_sambala_id, 'delete_product_template')
            return {"status_code": 500, "message": msg}


class ProductCategory(models.Model):
    _inherit = 'product.category'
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
        rec = super(ProductCategory, self).create(values)
        for res in rec:
            if not self._context.get('th_test_import', False) and res.env.ref(
                    'th_setup_parameters.th_apm_module').id in res.th_module_ids.ids:
                image_data = None

                if res.th_image:
                    try:
                        # Encode hình ảnh sang base64
                        image_data = base64.b64encode(res.th_image).decode('utf-8')
                    except Exception as e:
                        self._log_api('warning', f"Không thể encode image: {str(e)}", res.name, 'create_product_categ')
                data = {
                    "categ_sambala_id": res.id,
                    "categ_name_sambala": res.name,
                    "categ_parent_id_sambala": res.parent_id.id,
                    "type_of_categ": res.categ_type
                }
                if image_data:
                    data["image"] = image_data
                res.create_product_categ(data)
        return rec

    def write(self, values):
        # Add code here
        rec =  super(ProductCategory, self).write(values)
        for res in self:
            image_data = None

            if res.th_image:
                try:
                    # Encode hình ảnh sang base64
                    image_data = base64.b64encode(res.th_image).decode('utf-8')
                except Exception as e:
                    self._log_api('warning', f"Không thể encode image: {str(e)}", res.name, 'create_product_categ')
            data = {
                "categ_sambala_id": res.id,
                "categ_name_sambala": res.name,
                "categ_parent_id_sambala": res.parent_id.id,
                "type_of_categ": res.categ_type
            }
            if image_data:
                data["image"] = image_data
        if res and not self._context.get('th_test_import', False) and 'name' in values or 'parent_id' in values or 'type_of_categ' in values or 'th_image' in values:
            res.update_product_categ(data,res.id)
        return rec
    def unlink(self):
        """
        Gọi API xóa sản phẩm trên hệ thống 2E trước khi xóa trong Odoo.
        """

        # Gọi API xóa trước khi thực hiện unlink()
        for sambala_id in self:
            if sambala_id:  # Chỉ gọi API nếu có product_sambala_id hợp lệ
                self.delete_product_categ(sambala_id.id)

        # Xóa bản ghi trong Odoo
        return super().unlink()

    def create_product_categ(self, data):
        """
        Gửi thông tin danh mục sản phẩm đến hệ thống 2e thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'create_product_categ')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/product_category"
        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            data["image"] = True if data.get("image") else False  # Chỉ log có ảnh hay không để tránh log quá lớn
            if response.status_code == 200:
                self.with_context(th_sync=True).write({
                    'th_2e_id': response_data.get('product_categ')
                })
                msg = "✅ Tạo danh mục sản phẩm thành công!"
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
                self._log_api('success', msg, data, 'create_product_categ')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'create_product_categ')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'create_product_categ')
            return {"status_code": 500, "message": msg}

    def update_product_categ(self, data, categ_sambala_id):
        """
        Cập nhật danh mục sản phẩm trên hệ thống 2e thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'update_product_categ')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/product_category/{categ_sambala_id}"
        try:
            response = requests.put(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}
            data["image"] = True if data.get("image") else False  # Chỉ log có ảnh hay không để tránh log quá lớn
            if response.status_code == 200:
                msg = "✅ Sửa danh mục sản phẩm thành công!"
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
                self._log_api('success', msg, data, 'update_product_categ')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'update_product_categ')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            data["image"] = True if data.get("image") else False
            self._log_api('error', msg, data, 'update_product_categ')
            return {"status_code": 500, "message": msg}

    def delete_product_categ(self, categ_sambala_id):
        """
        Xóa danh mục sản phẩm trên hệ thống 2e thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, categ_sambala_id, 'delete_product_categ')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/product_category/{categ_sambala_id}"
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
                self._log_api('success', msg, categ_sambala_id, 'delete_product_categ')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, categ_sambala_id, 'delete_product_categ')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, categ_sambala_id, 'delete_product_categ')
            return {"status_code": 500, "message": msg}


class ProductProduct(models.Model):
    _inherit = 'product.product'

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
        # Add code here
        rec = super(ProductProduct, self).write(values)
        # Chuẩn bị dữ liệu order_type cho các dòng sản phẩm: vmc, vstep, eielts, hsk
        for res in self:
            # Xác định loại sản phẩm theo từng bản ghi để tránh lỗi singleton khi write nhiều dòng cùng lúc.
            if res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vmc').id:
                product_type = "vmc"
            elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vstep').id:
                product_type = "vstep"
            elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_ielts').id:
                product_type = "eielts"
            elif res.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_hsk').id:
                product_type = "hsk"
            elif res.th_origin_id.id == self.env.ref('th_apm_jlpt.th_origin_jlpt').id:
                product_type = "ejlpt"
            else:
                product_type = "unknown"
            data = {
                "name": res.name,
                "product_sambala_id": res.product_tmpl_id.id,
                "default_code": res.default_code,
                "product_pro_sambala_id": res.id,
                "product_type": product_type,
            }
            if res.th_e2_product_pro_id and not self._context.get('th_test_import', False) and (
                    'name' in values or 'default_code' in values or 'product_type' in values
            ):
                res.update_product_product(data,res.id)
        return rec

    def update_product_product(self, data, product_id):
        """
        Cập nhật thông tin sản phẩm trên hệ thống Sambala thông qua API.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'update_product_product')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/product_product/{product_id}"

        try:
            response = requests.put(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = "✅ Cập nhật sản phẩm thành công!"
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
                self._log_api('success', msg, data, 'update_product_product')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, 'update_product_product')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, data, 'update_product_product')
            return {"status_code": 500, "message": msg}

    def unlink(self):
        """
        Gọi API xóa biến sản phẩm trên hệ thống 2E trước khi xóa trong Odoo.
        """

        # Gọi API xóa trước khi thực hiện unlink()
        for sambala_id in self:
            if sambala_id:  # Chỉ gọi API nếu có product_sambala_id hợp lệ
                self.delete_product_product(sambala_id.id)

        # Xóa bản ghi trong Odoo
        return super().unlink()

    def delete_product_product(self, product_id):
        """
        Gọi API xóa sản phẩm trên hệ thống Sambala trước khi xóa trong Odoo.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, product_id, 'delete_product_product')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/product_product/{product_id}"

        try:
            response = requests.delete(url, headers=headers)

            if response.status_code == 200:
                msg = "✅ Xóa sản phẩm thành công!"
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
                self._log_api('success', msg, product_id, 'delete_product_product')
            else:
                response_data = response.json()
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self._log_api('error', msg, product_id, 'delete_product_product')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self._log_api('error', msg, product_id, 'delete_product_product')
            return {"status_code": 500, "message": msg}
