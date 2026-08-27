from odoo import models, api
import requests

class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.depends('th_receipt_expenditure_book_ids', 'th_receipt_expenditure_book_ids.th_link_state',
                 'th_receipt_expenditure_book_ids.th_amount', 'state', 'th_vat_invoice_date')
    def _compute_th_payment_status(self):
        super()._compute_th_payment_status()
        for move in self:
            # Trigger đồng bộ ngày xuất Hóa đơn GTGT lên E2 khi:
            # th_payment_status = 'paid' VÀ th_vat_invoice_date có giá trị
            if move.th_payment_status == 'paid' and move.th_vat_invoice_date and not move.th_invoice_date_synced:
                move._th_trigger_sync_vat_invoice_to_e2()

    def _th_trigger_sync_vat_invoice_to_e2(self):
        """
        Trigger đồng bộ ngày xuất hóa đơn GTGT lên E2 khi:
        - th_payment_status = 'paid' (đã thanh toán đầy đủ)
        - th_vat_invoice_date có giá trị (đã chọn ngày xuất HĐ GTGT)
        - Chưa từng gọi API trước đó (th_invoice_date_synced = False)

        Chỉ áp dụng với hóa đơn từ sàn TMĐT.
        """
        for move in self:
            # Chỉ xử lý hóa đơn bán (out_invoice)
            if move.move_type != 'out_invoice':
                continue

            # Chỉ xử lý khi chưa được đồng bộ
            if move.th_invoice_date_synced:
                continue

            # Kiểm tra điều kiện: thanh toán đầy đủ + có ngày xuất HĐ GTGT
            if move.th_payment_status != 'paid' or not move.th_vat_invoice_date:
                continue

            # Kiểm tra đơn hàng từ sàn TMĐT (ecm_type có giá trị)
            sale_order = self.env['sale.order'].search(
                [('invoice_ids', 'in', move.ids)], limit=1
            )
            if not sale_order or not sale_order.ecm_type:
                continue

            # Kiểm tra có ID trên E2 (th_order_vmc_id)
            if not sale_order.th_order_vmc_id:
                continue

            payload = {
                "order_sambala_id": sale_order.id,
                "status": "completed"
            }

            # Gọi API đồng bộ lên E2
            self._th_call_api_sync_vat_invoice_to_e2(move, sale_order, payload)

    def _th_call_api_sync_vat_invoice_to_e2(self, move, sale_order, payload):
        """
        Gọi API /api/v1/invoice/update_status lên E2.
        """
        try:
            th_api = self.env['th.api.server'].search(
                [('state', '=', 'deploy'), ('th_type', '=', 'e2')],
                limit=1, order='id desc'
            )
            if not th_api:
                self.env['th.log.api'].create({
                    'state': 'error',
                    'th_model': 'account.move',
                    'th_description': 'Không tìm thấy cấu hình API server E2 để đồng bộ ngày xuất hóa đơn.',
                    'th_input_data': {
                        'invoice_id': move.id,
                        'order_id': sale_order.id,
                        'th_order_vmc_id': sale_order.th_order_vmc_id,
                    },
                    'th_function_call': '_th_call_api_sync_vat_invoice_to_e2',
                })
                return False

            headers = {
                "api-key": th_api.th_api_key,
                "username": th_api.th_user_api,
                "Content-Type": "application/json"
            }

            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/v1/invoice/update_status"

            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()

            res_json = response.json()
            if res_json.get('state') == 'success':
                # Đánh dấu đã đồng bộ
                move.sudo().write({'th_invoice_date_synced': True})

                self.env['th.log.api'].create({
                    'state': 'success',
                    'th_model': 'account.move',
                    'th_description': f'Đồng bộ ngày xuất hóa đơn lên E2 thành công. order_e2_id: {sale_order.th_order_vmc_id}',
                    'th_input_data': str(payload),
                    'th_function_call': '_th_call_api_sync_vat_invoice_to_e2',
                    'th_record_id': move.id,
                })
                return True
            else:
                error_msg = res_json.get('message', 'Lỗi không xác định từ E2')
                self.env['th.log.api'].create({
                    'state': 'error',
                    'th_model': 'account.move',
                    'th_description': f'E2 trả về thất bại: {error_msg}',
                    'th_input_data': str(payload),
                    'th_function_call': '_th_call_api_sync_vat_invoice_to_e2',
                    'th_record_id': move.id,
                })
                return False

        except requests.exceptions.RequestException as e:
            self.env['th.log.api'].create({
                'state': 'error',
                'th_model': 'account.move',
                'th_description': f'Lỗi gọi API đồng bộ ngày xuất hóa đơn lên E2: {str(e)}',
                'th_input_data': {
                    'invoice_id': move.id,
                    'order_id': sale_order.id,
                    'th_order_vmc_id': sale_order.th_order_vmc_id,
                },
                'th_function_call': '_th_call_api_sync_vat_invoice_to_e2',
                'th_record_id': move.id,
            })
            return False
        except Exception as e:
            self.env['th.log.api'].create({
                'state': 'error',
                'th_model': 'account.move',
                'th_description': f'Lỗi hệ thống khi đồng bộ ngày xuất hóa đơn lên E2: {str(e)}',
                'th_input_data': {
                    'invoice_id': move.id,
                    'order_id': sale_order.id,
                    'th_order_vmc_id': sale_order.th_order_vmc_id,
                },
                'th_function_call': '_th_call_api_sync_vat_invoice_to_e2',
                'th_record_id': move.id,
            })
            return False
