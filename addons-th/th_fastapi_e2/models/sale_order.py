from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
import requests
from datetime import datetime
import json

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    th_order_ecm_id = fields.Integer('Id đơn hàng Ecommerce')

    def create_lead_account_move_e2(sale_order, res_partner, product_ids, fastapi, is_invoice=False, invoice_info=None):
        """
        Tạo APM Lead và xác nhận đơn hàng.
        :param sale_order: Đơn hàng vừa tạo (sale.order)
        :param res_partner: Đối tác (res.partner)
        :param product_ids: Danh sách ID sản phẩm trong đơn hàng
        :param fastapi: Instance của FastAPI có chứa Odoo environment
        :param is_invoice: Xuất hóa đơn VAT
        :param invoice_info: Thông tin người dùng nhập để xuất hóa đơn VAT
        """
        env = fastapi.env
        ref = env.ref
        # Tạo APM Lead nếu có trạng thái hợp lệ
        apm_state = env['th.apm.level'].search([('th_vstep_status', '=', True)], limit=1)
        apm_lead = None
        if sale_order.ecm_type == 'vstep':
            th_campaign_id = ref('th_apm.campaign_lead_vstep').id
            th_origin_id = ref('th_setup_parameters.th_origin_vstep').id
        elif sale_order.ecm_type in ('eielts', 'ielts'):
            th_campaign_id = ref('th_apm_ielts.campaign_lead_ielts').id
            th_origin_id = ref('th_setup_parameters.th_origin_ielts').id
        elif sale_order.ecm_type == 'hsk':
            th_campaign_id = ref('th_apm_hsk.campaign_lead_hsk').id
            th_origin_id = ref('th_setup_parameters.th_origin_hsk').id
        elif sale_order.ecm_type in ('ejlpt', 'jlpt'):
            th_campaign_id = ref('th_apm_jlpt.campaign_lead_jlpt').id
            th_origin_id = ref('th_apm_jlpt.th_origin_jlpt').id
        else:
            th_campaign_id = ref('th_apm.campaign_lead_ome').id
            th_origin_id = ref('th_setup_parameters.th_origin_vmc').id

        if apm_state:
            lead_vals = {
                'th_stage_id': apm_state.id if apm_state else False,
                'name': 'MỚI',
                'th_partner_id': res_partner.id,
                'th_source_group_id': ref('th_apm.e-commerce').id,
                'th_campaign_id': th_campaign_id,
                'th_origin_id': th_origin_id,
                'th_product_ids': product_ids,
                'th_ownership_unit_id': ref('th_setup_parameters.th_aum_ownership_unit').id
            }
            apm_lead = env['th.apm'].sudo().with_context(lead_auto=True).create(lead_vals)
            sale_order.th_apm_id = apm_lead.id
            sale_order.th_ownership_unit_id = apm_lead.th_ownership_unit_id
            # Liên kết Lead với đơn hàng
        # Ghi nhận thông tin hóa đơn vào Sale Order trước khi confirm để copy sang Invoice
        if is_invoice and invoice_info:
            vat_type = invoice_info.get("vat_type")
            sale_order_vals = {
                'th_request_invoice': True,
                'th_mail_invoice': True,
                'th_vat_type': vat_type,
                'th_buyer_name': invoice_info.get("buyer_name"),
                'th_invoice_email': invoice_info.get("invoice_email"),
                'th_phone_number': invoice_info.get("phone_number"),
                'th_vat_payment_method': invoice_info.get("payment_method"),
            }
            if vat_type == "personal":
                sale_order_vals.update({
                    'th_personal_address': invoice_info.get("personal_address"),
                    'th_citizen_id': invoice_info.get("citizen_id") or invoice_info.get("personal_cccd"),
                    'th_vat_number': invoice_info.get("tax_code") or invoice_info.get("company_tax"),
                })
            elif vat_type == "company":
                sale_order_vals.update({
                    'th_company_name': invoice_info.get("company_name"),
                    'th_company_address': invoice_info.get("company_address"),
                    'th_vat_number': invoice_info.get("tax_code") or invoice_info.get("company_tax"),
                    'th_budget_unit_code': invoice_info.get("budget_relation_code"),
                })
            sale_order.write(sale_order_vals)
        # Xác nhận đơn hàng
        sale_order.action_confirm()
        # Trường hợp có thông tin xuất hóa đơn
        if is_invoice and invoice_info and sale_order.invoice_ids:
            vat_type = invoice_info.get("vat_type")
            if vat_type == "personal":
                sale_order.invoice_ids.write({
                    "th_invoice_type": "personal_invoice",
                    "th_personal_cccd": invoice_info.get("citizen_id") or invoice_info.get("personal_cccd"),
                    "th_personal_address": invoice_info.get("personal_address"),
                    "th_buyer_name": invoice_info.get("buyer_name"),
                    "th_invoice_email": invoice_info.get("invoice_email"),
                    "th_phone_number": invoice_info.get("phone_number"),
                    "th_vat_payment_method": invoice_info.get("payment_method"),
                    "th_vat_number": invoice_info.get("tax_code") or invoice_info.get("company_tax"),
                })
            elif vat_type == "company":
                sale_order.invoice_ids.write({
                    "th_invoice_type": "company_invoice",
                    "th_company_name": invoice_info.get("company_name"),
                    "th_company_address": invoice_info.get("company_address"),
                    "th_company_tax": invoice_info.get("tax_code") or invoice_info.get("company_tax"),
                    "th_vat_number": invoice_info.get("tax_code") or invoice_info.get("company_tax"),
                    "th_budget_unit_code": invoice_info.get("budget_relation_code"),
                    "th_buyer_name": invoice_info.get("buyer_name"),
                    "th_invoice_email": invoice_info.get("invoice_email"),
                    "th_phone_number": invoice_info.get("phone_number"),
                    "th_vat_payment_method": invoice_info.get("payment_method"),
                })
        return {"lead_id": apm_lead.id if apm_lead else None}

    def create_lead_account_move_with_invoice(sale_order, res_partner, product_ids, is_invoice, invoice_info, fastapi):
        """
        Tạo APM Lead và xác nhận đơn hàng.

        :param sale_order: Đơn hàng vừa tạo (sale.order)
        :param res_partner: Đối tác (res.partner)
        :param product_ids: Danh sách ID sản phẩm trong đơn hàng
        :param is_invoice: Xuất hóa đơn VAT
        :param invoice_info: Thông tin người dùng nhập để xuất hóa đơn VAT
        :param fastapi: Instance của FastAPI có chứa Odoo environment
        """
        env = fastapi.env
        ref = env.ref
        # Tạo APM Lead nếu có trạng thái hợp lệ
        apm_state = env['th.apm.level'].search([('th_vstep_status', '=', True)], limit=1)
        apm_lead = None

        if sale_order.ecm_type == 'vstep':
            th_campaign_id = ref('th_apm.campaign_lead_vstep').id
            th_origin_id = ref('th_setup_parameters.th_origin_vstep').id
        elif sale_order.ecm_type in ('eielts', 'ielts'):
            th_campaign_id = ref('th_apm_ielts.campaign_lead_ielts').id
            th_origin_id = ref('th_setup_parameters.th_origin_ielts').id
        elif sale_order.ecm_type == 'hsk':
            th_campaign_id = ref('th_apm_hsk.campaign_lead_hsk').id
            th_origin_id = ref('th_setup_parameters.th_origin_hsk').id
        elif sale_order.ecm_type in ('ejlpt', 'jlpt'):
            th_campaign_id = ref('th_apm_jlpt.campaign_lead_jlpt').id
            th_origin_id = ref('th_apm_jlpt.th_origin_jlpt').id
        else:
            th_campaign_id = ref('th_apm.campaign_lead_ome').id
            th_origin_id = ref('th_setup_parameters.th_origin_vmc').id

        if apm_state:
            apm_lead = env['th.apm'].sudo().with_context(lead_auto=True).create({
                'th_stage_id': apm_state.id if apm_state else False,
                'name': 'MỚI',
                'th_partner_id': res_partner.id,
                'th_source_group_id': ref('th_apm.e-commerce').id,
                'th_campaign_id': th_campaign_id,
                'th_origin_id': th_origin_id,
                'th_product_ids': product_ids,
                'th_ownership_unit_id': ref('th_setup_parameters.th_aum_ownership_unit').id,
                "th_is_web_order": True
            })
            sale_order.th_apm_id = apm_lead.id
            sale_order.th_ownership_unit_id = apm_lead.th_ownership_unit_id
            # Liên kết Lead với đơn hàng
        # Ghi nhận thông tin hóa đơn vào Sale Order trước khi confirm để copy sang Invoice
        if is_invoice and invoice_info:
            vat_type = invoice_info.get("vat_type")
            sale_order_vals = {
                'th_request_invoice': True,
                'th_mail_invoice': True,
                'th_vat_type': vat_type,
                'th_buyer_name': invoice_info.get("buyer_name"),
                'th_invoice_email': invoice_info.get("invoice_email"),
                'th_phone_number': invoice_info.get("phone_number"),
                'th_vat_payment_method': invoice_info.get("payment_method"),
            }
            if vat_type == "personal":
                sale_order_vals.update({
                    'th_personal_address': invoice_info.get("personal_address"),
                    'th_citizen_id': invoice_info.get("citizen_id") or invoice_info.get("personal_cccd"),
                })
            elif vat_type == "company":
                sale_order_vals.update({
                    'th_company_name': invoice_info.get("company_name"),
                    'th_company_address': invoice_info.get("company_address"),
                    'th_vat_number': invoice_info.get("tax_code") or invoice_info.get("company_tax"),
                    'th_budget_unit_code': invoice_info.get("budget_relation_code"),
                })
            sale_order.write(sale_order_vals)

        # Xác nhận đơn hàng
        sale_order.action_confirm()

        # Trường hợp có thông tin xuất hóa đơn
        if is_invoice and invoice_info and sale_order.invoice_ids:
            vat_type = invoice_info.get("vat_type")
            if vat_type == "personal":
                sale_order.invoice_ids.write({
                    "th_invoice_type": "personal_invoice",
                    "th_personal_cccd": invoice_info.get("citizen_id") or invoice_info.get("personal_cccd"),
                    "th_personal_address": invoice_info.get("personal_address"),
                    "th_buyer_name": invoice_info.get("buyer_name"),
                    "th_invoice_email": invoice_info.get("invoice_email"),
                    "th_phone_number": invoice_info.get("phone_number"),
                    "th_vat_payment_method": invoice_info.get("payment_method"),
                })
            elif vat_type == "company":
                sale_order.invoice_ids.write({
                    "th_invoice_type": "company_invoice",
                    "th_company_name": invoice_info.get("company_name"),
                    "th_company_address": invoice_info.get("company_address"),
                    "th_company_tax": invoice_info.get("tax_code") or invoice_info.get("company_tax"),
                    "th_vat_number": invoice_info.get("tax_code") or invoice_info.get("company_tax"),
                    "th_budget_unit_code": invoice_info.get("budget_relation_code"),
                    "th_buyer_name": invoice_info.get("buyer_name"),
                    "th_invoice_email": invoice_info.get("invoice_email"),
                    "th_phone_number": invoice_info.get("phone_number"),
                    "th_vat_payment_method": invoice_info.get("payment_method"),
                })

        return {"lead_id": apm_lead.id if apm_lead else None}

    def _log_api(self, state, description, input_data, function_name):
        self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': str(input_data),
            'th_function_call': function_name,
            'is_log_fast_api': True,
            'th_record_id': self.id,
            # 'th_fastapi_endpoint_id': self.id,
        })

    def write(self, vals):
        res = super(SaleOrder, self).write(vals)
        if self.env.context.get('th_sync'):
            return res

        e2_trigger_fields = {'th_status', 'th_ecm_state', 'state', 'order_line', 'th_cohort_id', 'th_cohort_class_id'}
        if not any(k in vals for k in e2_trigger_fields):
            return res

        ctx = self._context
        th_status = vals.get('th_status')
        test_import = ctx.get('th_test_import', False)
        origin_vmc = self.env.ref('th_setup_parameters.th_origin_vmc').id
        origin_vstep = self.env.ref('th_setup_parameters.th_origin_vstep').id
        origin_eielts = self.env.ref('th_setup_parameters.th_origin_ielts').id
        origin_hsk = self.env.ref('th_setup_parameters.th_origin_hsk').id
        origin_jlpt = self.env.ref('th_apm_jlpt.th_origin_jlpt').id
        origin_ome_care = getattr(self.env.ref('th_apm_ome.th_origin_ome_care', raise_if_not_found=False), 'id', None)

        for rec in self:
            is_vmc = rec.th_origin_id.id == origin_vmc
            is_vstep = rec.th_origin_id.id == origin_vstep
            is_eielts = rec.th_origin_id.id == origin_eielts
            is_hsk = rec.th_origin_id.id == origin_hsk
            is_jlpt = rec.th_origin_id.id == origin_jlpt
            is_ome_care = bool(origin_ome_care and rec.th_origin_id.id == origin_ome_care)
            is_sync_origin = is_vmc or is_vstep or is_eielts or is_hsk or is_jlpt or is_ome_care

            # Cập nhật trạng thái đơn hàng
            if ((th_status and th_status != 'draft' and rec.ecm_type != 'ecm_ome'  and rec.th_order_vmc_id and not test_import and is_sync_origin)
                    or (vals.get('state') == 'cancel' and rec.th_order_vmc_id and not test_import and is_sync_origin)):
                rec.th_update_status_sale_order()
            elif rec.ecm_type == 'ecm_ome' and vals.get('th_ecm_state'):
                if th_status == 'completed' or th_status == 'canceled':
                    rec.th_update_status_sale_order()
            elif rec.ecm_type == 'ecm_ome' and rec.th_order_vmc_id and not test_import:
                if vals.get('state') == 'cancel' or th_status in ('completed', 'canceled'):
                    self.env.cr.postcommit.add(rec.th_update_status_sale_order)
            # Logic VMC
            if rec.state == 'sale' and rec.order_line and rec.th_apm_id and not rec.th_order_vmc_id and not rec.th_is_a_simple_lesson and not test_import and is_vmc:
                if rec.th_apm_id.th_ecommerce_platform and not rec.th_order_vmc_id and rec.th_updated:
                    rec.th_create_order(rec)
                    if rec.th_status == 'completed':
                        rec.th_update_status_sale_order()
                elif not rec.th_apm_id.th_ecommerce_platform:
                    rec.th_create_order(rec)
                    if rec.th_status == 'completed':
                        rec.th_update_status_sale_order()
            # Logic VSTEP, eIELTS, HSK, eJLPT
            if rec.state == 'sale' and rec.th_apm_company_id and rec.th_cohort_id and not rec.th_order_vmc_id and not test_import and (is_vstep or is_eielts or is_hsk or is_jlpt):
                rec.th_create_order(rec)
                if rec.th_status == 'completed':
                    rec.th_update_status_sale_order()

            # Cập nhật class/cohort cho partner (VSTEP, eIELTS, HSK, eJLPT)
            if any(k in vals for k in ('th_cohort_id', 'th_cohort_class_id')):
                if rec.th_cohort_class_id and rec.th_cohort_id:
                    rec.partner_id.write({
                        'th_class_name': rec.th_cohort_class_id.th_class_code,
                        'th_cohort_code': rec.th_cohort_id.th_cohort_code,
                    })

        return res

    def th_create_order(self, rec):
        """
        Gọi API để tạo đơn hàng trên hệ thống 2E.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, rec, 'th_create_order')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        url = f"{th_api.th_url_api}{th_api.th_api_root}/order"


        # Chuẩn bị dữ liệu order_type cho các dòng sản phẩm: vmc, vstep, eielts, hsk
        if rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vmc').id:
            is_combo = any(
                getattr(line.product_id, 'th_type_product_vstep', None) in ('combo', 'combo_service') or
                getattr(line.product_id, 'is_combo', False)
                for line in rec.order_line
            )
            if rec.th_cohort_id or is_combo:
                order_type = "ecm_ome_care"
            else:
                order_type = "vmc"
        elif rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vstep').id:
            order_type = "vstep"
            company_sambala = rec.th_apm_company_id
            if not company_sambala:
                msg = "Không tìm thấy thông tin đơn vị."
                self._log_api('error', msg, rec, 'th_create_order')
                return {"status_code": 500, "message": msg}
        elif rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_ielts').id:
            order_type = "eielts"
        elif rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_hsk').id:
            order_type = "hsk"
        elif rec.th_origin_id.id == self.env.ref('th_apm_jlpt.th_origin_jlpt').id:
            order_type = "ejlpt"
        else:
            order_type = "unknown"

        order_detail = {
            "order_type": order_type,
            "status": rec.state,
            "pricelist_sambala_id": rec.pricelist_id.id,
            "order_sambala_id": rec.id,
            "ecm_source": getattr(rec, 'ecm_source', ""),
            "items": [
                {
                    "default_code": line.product_id.default_code if line.product_id.default_code else '',
                    "quantity": line.product_uom_qty,
                    "discount": line.discount,
                    "price_unit": line.price_unit,
                    "is_service": line.product_id.type == 'service',
                    "subtotal": line.price_subtotal
                }
                for line in rec.order_line if not line.reward_id
            ],
        }

        # Thêm cohort_sambala_id cho VSTEP, eIELTS, HSK (nếu có)
        if order_type in ("vstep", "eielts", "hsk", "ejlpt") and rec.th_cohort_id:
            order_detail["cohort_code"] = rec.th_cohort_id.th_cohort_code

        data = {
            "userinfo": {
                "name": rec.partner_id.name,
                "phone": rec.partner_id.phone,
                "username": rec.th_username,
                "crm_code": rec.partner_id.th_customer_code,
                "email": rec.partner_id.email or "",
                "dob": getattr(rec.partner_id, 'th_birthday', "").strftime('%Y-%m-%d') if rec.partner_id and rec.partner_id.th_birthday else "",
                # "user_type" : "",
            },
            "order_detail": order_detail
        }
        if order_type == "vstep":
            data["userinfo"]["company_sambala_id"] = company_sambala.id
        
        # Thêm thông tin class_name và cohort_code cho VSTEP, eIELTS, HSK
        if order_type in ("vstep", "eielts", "hsk", "ejlpt") and rec.th_cohort_id:
            if rec.th_cohort_class_id:
                data["userinfo"]["class_name"] = rec.th_cohort_class_id.th_class_code
            # data["userinfo"]["cohort_code"] = rec.th_cohort_id.th_cohort_code

            
        # Thêm student_code nếu có
        if rec.partner_id.th_student_code:
            data["userinfo"]["student_code"] = rec.partner_id.th_student_code
            
        # Thêm institution nếu có (từ APM)
        if rec.th_apm_id and rec.th_apm_id.th_institution:
            data["userinfo"]["institution"] = rec.th_apm_id.th_institution
            
        # Xử lý mã khuyến mãi và reward_id
        reward_ids = {line.reward_id.id for line in rec.order_line if line.reward_id}
        if reward_ids:
            discount_code_rules = self.env['loyalty.program'].search([
                ('reward_ids', 'in', list(reward_ids)),
                ('program_type', '=', 'promo_code')
            ]).mapped('rule_ids.code')
            data["order_detail"]["discount_code"] = discount_code_rules[0] if discount_code_rules else ''
            data["order_detail"]["reward_sambala_id"] = next(iter(reward_ids), None)


        try:
            response = requests.post(url, headers=headers, data=json.dumps(data))
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}

            if response.status_code == 200:
                msg = f"✅ Tạo đơn hàng thành công! (ID: {rec.id})"
                self.with_context(th_sync=True).write({
                    'th_order_vmc_id': response_data.get("order_e2_id")
                })
                self.message_post(body=msg)
                self.env['bus.bus']._sendone(
                    self.env.user.partner_id,
                    "simple_notification",
                    {"title": "Thông báo", "message": msg, "sticky": False, "warning": False}
                )
                self._log_api('success', msg, data, 'th_create_order')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self.message_post(body=msg)
                self._log_api('error', msg, data, 'th_create_order')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self.message_post(body=msg)
            self._log_api('error', msg, data, 'th_create_order')
            return {"status_code": 500, "message": msg}

    def th_update_status_sale_order(self):
        """
            Gửi yêu cầu cập nhật trạng thái đơn hàng lên hệ thống E2 (VMC/VSTEP/EIELTS/HSK/EJLPT).
            Update trạng thái kích hoạt tài khoản.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            for rec in self:
                self._log_api('error', msg, rec, 'th_update_status_sale_order')
            return {"status_code": 500, "message": msg}

        headers = {
            "api-key": th_api.th_api_key,
            "username": th_api.th_user_api,
            "Content-Type": "application/json"
        }

        for rec in self:
            if not rec.th_order_vmc_id:
                continue

            url = f"{th_api.th_url_api}{th_api.th_api_root}/order/update_status/{rec.id}"
            
            # Xác định order_type dựa trên th_origin_id
            if rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vmc').id:
                order_type = "vmc"
            elif rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_vstep').id:
                order_type = "vstep"
            elif rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_ielts').id:
                order_type = "eielts"
            elif rec.th_origin_id.id == self.env.ref('th_setup_parameters.th_origin_hsk').id:
                order_type = "hsk"
            elif rec.th_origin_id.id == self.env.ref('th_apm_jlpt.th_origin_jlpt').id:
                order_type = "ejlpt"
            else:
                order_type = "unknown"

            
            # status = "cancel" if rec.th_status in ('canceled', 'cancel') or rec.state == 'cancel' else rec.th_status
            data = {
                "order_type": order_type,
                "status": rec.th_status,
                "order_sambala_id": rec.id
            }
            
            if rec.ecm_type == "ecm_ome":
                data["ecm_state"] = rec.th_ecm_state

            if not th_api:
                msg = "Không tìm thấy cấu hình API server đang hoạt động."
                self._log_api('error', msg, data, 'th_update_status_sale_order')
                continue

            if not rec.th_order_vmc_id:
                continue

            url = f"{th_api.th_url_api}{th_api.th_api_root}/order/update_status/{rec.id}"

            try:
                response = requests.put(url, headers=headers, data=json.dumps(data))
                try:
                    response_data = response.json()
                except ValueError:
                    response_data = {}
                if not isinstance(response_data, dict):
                    response_data = {}
                if response.status_code == 200:
                    msg = f"✅ Cập nhật trạng thái đơn hàng thành công! (ID: {rec.id}, Trạng thái: {rec.th_status})"
                    self.env['bus.bus']._sendone(
                        self.env.user.partner_id,
                        "simple_notification",
                        {"title": "Thông báo", "message": msg, "sticky": False, "warning": False}
                    )
                    self._log_api('success', msg, { "request": data, "response": response_data }, 'th_update_status_sale_order')

                    # Xử lý activation theo từng loại đơn hàng
                    if order_type == 'vmc':
                        self.th_process_vmc_activation(rec, response_data)
                    elif order_type in ('vstep', 'eielts', 'hsk', 'ejlpt'):
                        self.th_process_combo_activation(rec, response_data)
                else:
                    msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                    self._log_api('error', msg,  { "request": data, "response": response_data }, 'th_update_status_sale_order')
                    return {"status_code": response.status_code, "message": msg}

            except requests.exceptions.RequestException as e:
                msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
                self._log_api('error', msg, data, 'th_update_status_sale_order')
                return {"status_code": 500, "message": msg}

    def th_process_vmc_activation(self, rec, response_data):
        """
        Xử lý phản hồi kích hoạt từ VMC.
        :param rec: record sale order
        :param response_data: dữ liệu phản hồi từ hệ thống 2e
        """

        account_data = response_data.get('account', {})
        courses_data = response_data.get('courses', [])

        if account_data.get('status'):
            rec.sudo().write({'th_account_status': account_data['status']})
            if account_data.get('message'):
                rec.message_post(body=account_data['message'])

        status_account = self.env["th.apm.active.account"].sudo().search([
            ("th_sale_order_id", "=", rec.id),
            ("th_stage", "!=", 'l4')
        ])
        status_account.th_description = response_data
        if not status_account:
            return

        if account_data.get('status') == 'error' and account_data.get('message'):
            status_account.message_post(body=account_data['message'])

        if courses_data:
            for line in status_account.th_apm_active_account_line_ids:
                for course in courses_data:
                    if line.th_default_code == course.get('default_code'):
                        line.th_waiting_reason = course.get('message', '')
                        line.th_course_activation_status = 'opened' if course.get(
                            'status') == 'success' else 'wait_for_open'

    def th_process_combo_activation (self, rec, response_data):
        """
            Xử lý kết quả gán combo từ API VSTEP, eIELTS, HSK, eJLPT cho đơn hàng.

            :param rec: record sale order
            :param response_data: dữ liệu phản hồi từ hệ thống 2e
        """
        courses = response_data.get('courses', [])
        userinfor = response_data.get('userinfor')
        status_account = self.env["th.apm.active.account"].sudo().search([
            ("th_sale_order_id", "=", rec.id),
            ("th_stage", "!=", 'l4')
        ])
        if not courses or not status_account:
            return

        all_lines_opened = True
        for line in status_account.th_apm_active_account_line_ids:
            combo_code = line.th_default_code
            related_courses = [c for c in courses if c.get('course_combo_shortname') == combo_code]
            if not related_courses:
                continue

            all_success = all(c.get('status') == 'success' for c in related_courses)
            if all_success:
                line.th_course_activation_status = 'opened'
                line.th_waiting_reason = 'Gán combo thành công!'
            else:
                line.th_course_activation_status = 'wait_for_open'
                line.th_waiting_reason = 'Gán combo thất bại. Truy cập mô tả để biết thêm chi tiết!'
                all_lines_opened = False

        rec.write({'th_account_status': "success" if all_lines_opened else "error"})
        status_account.th_description = response_data

        if userinfor:
            message = userinfor.get('message', '')
            if message:
                suffix = "thành công" if all_lines_opened else "lỗi"
                full_msg = f"📌 Thông báo từ hệ thống E2: {message} và gán khóa học {suffix}"
                status_account.message_post(body=full_msg)
                rec.message_post(body=full_msg)


    def th_update_sale_order_state(self, state_data):
        """
            Cập nhật trạng thái đơn hàng từ E2 (ecm_state).
            :param state_data: Object chứa order_type, status, ecm_state, payment_method
        """
        try:
            # Chuẩn bị dữ liệu cập nhật
            update_vals = {}
            if state_data.ecm_state and state_data.ecm_state == 'cancelled':
                update_vals['state'] = 'cancel'
                update_vals['th_status'] = 'canceled'
            # Cập nhật trạng thái ECM (pending_payment, paid, processing, shipped, delivered, cancelled)
            if state_data.ecm_state:
                update_vals['th_ecm_state'] = state_data.ecm_state

            # Cập nhật phương thức thanh toán (momo, vnpay, onepay, ...)
            if state_data.payment_method:
                update_vals['th_payment_method'] = state_data.payment_method

            # Thực hiện cập nhật
            if update_vals:
                self.write(update_vals)

            # Logic tạo phiếu thu tự động
            if state_data.payment_method and state_data.payment_method in ('momo', 'vnpay', 'onepay', 'bank', 'cod'):
                if not self.invoice_ids:
                    return {
                        "status_code": 400,
                        "message": "Đơn hàng không có hóa đơn để tạo phiếu thu"
                    }
                
                account_journal = self.env['account.journal'].sudo().search(
                    [('th_payment_auto', '=', state_data.payment_method)], limit=1)
                
                if not account_journal:
                    return {
                        "status_code": 400,
                        "message": f"Không tìm thấy sổ nhật ký cấu hình cho {state_data.payment_method}"
                    }
                
                # Gọi Queue Job xử lý phiếu thu
                self.with_delay().create_e2_payment_receipt(state_data.model_dump(), account_journal.id)
            # ---------------------------------------

            # Log thành công
            msg = f"Cập nhật trạng thái ECM: {state_data.ecm_state}, Phương thức: {state_data.payment_method}"
            self._log_api('success', msg, state_data, 'th_update_sale_order_state')
            return {
                "status_code": 200,
                "message": "✅ Cập nhật trạng thái đơn hàng và tạo phiếu thu thành công!" if state_data.payment_method in ('momo', 'vnpay', 'onepay', 'bank', 'cod') else "✅ Cập nhật trạng thái đơn hàng thành công!",            }

        except Exception as e:
            error_msg = f"❌ Lỗi cập nhật trạng thái: {str(e)}"
            self._log_api('error', error_msg, state_data, 'th_update_sale_order_state')
            return {
                "status_code": 500,
                "message": error_msg
            }


    def create_e2_payment_receipt(self, data, account_journal_id):
        """
        Tạo phiếu thu tự động khi nhận kết quả thanh toán từ E2.
        Phiếu thu được liên kết với hóa đơn thu đã tạo ra từ đơn hàng.

        :param data: dict chứa thông tin thanh toán (payment_method, ecm_state,...)
        :param account_journal_id: id của sổ nhật ký tương ứng cổng thanh toán
        """
        self.ensure_one()

        if not self.invoice_ids:
            raise ValueError("Đơn hàng %s không có hóa đơn." % self.name)

        payment_method = data.get('payment_method')

        if payment_method is None:
            raise ValueError("Không có giá trị payment_method trong data.")

        # Lấy hóa đơn đầu tiên ở trạng thái posted
        invoice = self.invoice_ids.filtered(lambda inv: inv.state == 'posted')
        if not invoice:
            # Nếu không có hóa đơn posted, lấy hóa đơn đầu tiên
            invoice = self.invoice_ids[0]
        else:
            invoice = invoice[0]

        # Kiểm tra xem hóa đơn này đã có phiếu thu nào chưa để tránh tạo trùng lặp
        existing_receipt = self.env['th.receipt.expenditure.book'].sudo().search([
            ('th_account_move_id', '=', invoice.id),
            ('th_payment_type', '=', 'inbound')
        ], limit=1)
        if existing_receipt:
            return existing_receipt

        # Lấy số tiền từ hóa đơn (toàn bộ giá trị hóa đơn)
        amount = invoice.amount_total

        # Tạo phiếu thu liên kết với hóa đơn
        receipt = self.env['th.receipt.expenditure.book'].sudo().create({
            'th_payment_type': 'inbound',
            'th_account_move_id': invoice.id,
            'th_accounting_date': fields.Date.today(),
            'th_account_journal_id': account_journal_id,
            'th_amount': amount,
            'th_description': 'Thanh toán qua cổng %s từ sàn TMĐT' % payment_method,
            'th_payment_method': payment_method,
        })

        # Cập nhật phương thức thanh toán trên hóa đơn
        invoice.sudo().write({'th_payment_method': payment_method})

        return receipt
