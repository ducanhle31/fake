from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError
import requests



class SaleOrder(models.Model):
    _inherit = "sale.order"

    th_order_ecm_id = fields.Integer('Id đơn hàng Ecommerce')

    def _log_api(self, state, description, input_data, function_name):
        self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': str(input_data),
            'th_function_call': function_name,
            'is_log_fast_api': True,
            'th_record_id': self.id,
        })

    def create_lead_account_move(sale_order, res_partner, product_ids, fastapi):
        """
        Tạo APM Lead và xác nhận đơn hàng.

        :param sale_order: Đơn hàng vừa tạo (sale.order)
        :param res_partner: Đối tác (res.partner)
        :param product_ids: Danh sách ID sản phẩm trong đơn hàng
        :param fastapi: Instance của FastAPI có chứa Odoo environment
        """
        env = fastapi.env
        ref = env.ref
        # Tạo APM Lead nếu có trạng thái hợp lệ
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
                'th_ownership_unit_id': ref('th_setup_parameters.th_aum_ownership_unit').id
            })
            sale_order.th_apm_id = apm_lead.id
            sale_order.th_ownership_unit_id = apm_lead.th_ownership_unit_id
            # Liên kết Lead với đơn hàng
        # Xác nhận đơn hàng
        sale_order.action_confirm()
        return {"lead_id": apm_lead.id if apm_lead else None}

    def write(self, values):
        result = super(SaleOrder, self).write(values)
        for rec in self:
            if values.get('th_complete_payment', False) and rec.th_order_ecm_id:
                rec.update_order_status()
        return result

    def update_order_status(self):
        """
        Hàm cập nhật trạng thái đơn hàng trên hệ thống thông qua API.
        Args:
            data (dict): Dữ liệu đầu vào, bao gồm thông tin đơn hàng, trạng thái cần cập nhật và phương thức thanh toán
        Raises:
            ValidationError: Nếu không có ID đơn hàng trong dữ liệu.
            UserError: Nếu không tìm thấy cấu hình API hoặc lỗi từ API trả về.
        """
        # order_id = data.pop('order_id', None)
        order_id = self.th_order_ecm_id or None
        if not order_id:
            raise ValidationError('Vui lòng chọn đơn hàng để cập nhật trạng thái!')

        data = {
            "order_id": self.th_order_ecm_id,
            "status": 'done',
            "payment_method": self.th_payment_method
        }

        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'ecm')],
            limit=1, order='id desc'
        )

        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, data, 'update_order_status')
            return {"status_code": 500, "message": msg}

        headers = {
            "Authorization": f"Bearer {th_api.th_api_key}"  or "",
            "Content-Type": "application/json"
        }

        # Cấu hình URL theo ecm_type của đơn hàng là OME/VSTEP
        api_root = (th_api.th_api_root or '').strip('/')

        if self.ecm_type == 'ome':
            base_url = th_api.th_ome_url_api
            domain_name = 'OME'
        elif self.ecm_type == 'vstep':
            base_url = th_api.th_vstep_url_api
            domain_name = 'VSTEP'
        else:
            base_url = th_api.th_url_api
            domain_name = 'API mặc định'

        if not base_url:
            msg = f"Domain {domain_name} chưa được cấu hình."
            self._log_api('error', msg, data, 'update_order_status')
            return {"status_code": 500, "message": msg}

        base_url = base_url.rstrip('/')
        if api_root:
            url = f"{base_url}{api_root}/order/webhook_payment"
        else:
            url = f"{base_url}/order/webhook_payment"

        try:
            response = requests.post(url, json=data, headers=headers)
            try:
                response_data = response.json()
            except ValueError:
                response_data = {}
            if response.status_code == 200:
                msg = "✅ Cập nhật trạng thái thanh toán đơn hàng thành công!"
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
                self._log_api('success', msg, data, 'update_order_status')
            else:
                msg = f"⚠️ Lỗi từ API: {response_data.get('detail', 'Không rõ lỗi')}"
                self.message_post(body=msg)
                self._log_api('error', msg, data, 'update_order_status')
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"❌ Lỗi hệ thống khi gọi API: {str(e)}"
            self.message_post(body=msg)
            self._log_api('error', msg, data, 'update_order_status')
            return {"status_code": 500, "message": msg}

    @api.model
    def async_data_from_b2b_template(self, data=None):
        try:
            sale_order = self.env['sale.order'].sudo().search([('id', '=', data.get('sale_id'))])
            if sale_order:
                partner = self.env['res.partner'].sudo().search(['|', ('phone', '=', data.get('phone')), ('email', '=', data.get('email'))], limit=1)

                if partner:
                    vals_id = {'partner_id': partner.id,
                               'th_updated': True,
                               'th_username': data.get('phone')
                               }
                    vals_partner_id = {'th_partner_id': item['id'] for item in partner}
                    th_apm_id = sale_order.th_apm_id
                    sale_id = int(data.get('sale_id'))

                    write_apm = self.env['th.apm'].sudo().browse(th_apm_id.id).write(vals_partner_id)

                    # write_sale = self.env['sale.order'].sudo().browse(sale_id).with_context(th_update=True).write(vals_id)
                    sale_order_list = self.env['sale.order'].sudo().search([('th_apm_id', '=', th_apm_id.id)])
                    if sale_order_list:
                        for rec in sale_order_list:
                            rec.sudo().with_context(th_updated=True).write(vals_id)
                            if sale_order.th_notification == False:
                                note = _("Đơn hàng %s đã được cập nhật thông tin khách hàng", sale_order.name)
                                account = self.env['th.apm.active.account'].search(
                                    [('th_sale_order_id', '=', sale_order.id)])
                                if account:
                                    account.write({'th_customer_name': sale_order.partner_id.name,
                                                   'th_customer_code': sale_order.partner_id.th_customer_code,
                                                   'th_customer_phone': sale_order.partner_id.phone,
                                                   'th_customer_email': sale_order.partner_id.email,
                                                   'th_sale_order_id': sale_order.id})

                                sale_order.activity_schedule(
                                    'th_apm.th_apm_icon',
                                    note=note,
                                    user_id=sale_order.create_uid.id
                                )
                                if sale_order.th_apm_id.th_apm_team_id.manager_id:
                                    sale_order.activity_schedule(
                                        'th_apm.th_apm_icon',
                                        note=note,
                                        user_id=sale_order.th_apm_id.th_apm_team_id.manager_id.id
                                    )
                            if rec.invoice_ids:
                                for invoice_id in rec.invoice_ids:
                                    # write_invoice = invoice_id.sudo().with_context(check_move_validity=False).write(
                                    #     vals_id)
                                    try:
                                        # Cập nhật partner_id bằng SQL
                                        self.env.cr.execute("""
                                                UPDATE account_move
                                                SET partner_id = %s
                                                WHERE id = %s
                                            """, (vals_id.get('partner_id'), invoice_id.id))
                                    except Exception as e:
                                        raise UserError(f"Lỗi cập nhật hóa đơn {invoice_id.id}: {str(e)}")
                                invoices = self.env['account.move'].browse(rec.invoice_ids.ids)
                                invoices.recompute()
                                invoices.write({"partner_shipping_id": partner.id,
                                                "th_customer_code": partner.th_customer_code,
                                                "invoice_partner_display_name": partner.name})

                else:
                    partner_id = sale_order.partner_id
                    partner = partner_id.write({
                        'name': data.get('name'),
                        'phone': data.get('phone'),
                        'email': data.get('email')
                    })
                    vals_id = {'th_updated': True,
                               'th_username': data.get('phone')
                               }
                    write_sale = sale_order.write(vals_id)
                    if sale_order.th_notification == False:
                        note = _("Đơn hàng %s đã được cập nhật thông tin khách hàng", sale_order.name)
                        account = self.env['th.apm.active.account'].search([('th_sale_order_id', '=', sale_order.id)])
                        if account:
                            account.write({'th_customer_name': sale_order.partner_id.name,
                                           'th_customer_code': sale_order.partner_id.th_customer_code,
                                           'th_customer_phone': sale_order.partner_id.phone,
                                           'th_customer_email': sale_order.partner_id.email,
                                           'th_sale_order_id': sale_order.id})

                        sale_order.activity_schedule(
                            'th_apm.th_apm_icon',
                            note=note,
                            user_id=sale_order.create_uid.id
                        )
                        if sale_order.th_apm_id.th_apm_team_id.manager_id:
                            sale_order.activity_schedule(
                                'th_apm.th_apm_icon',
                                note=note,
                                user_id=sale_order.th_apm_id.th_apm_team_id.manager_id.id
                            )
            return True
        except Exception as e:
            raise ValidationError(e)


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    reward_id_sam = fields.Integer(string="Id phần thưởng" )


