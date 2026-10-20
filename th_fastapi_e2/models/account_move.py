from odoo import models, api
import requests

class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.depends('th_receipt_expenditure_book_ids', 'th_receipt_expenditure_book_ids.th_link_state',
                 'th_receipt_expenditure_book_ids.th_amount', 'state')
    def _compute_th_payment_status(self):
        super()._compute_th_payment_status()
        for move in self:
            # Bỏ qua các bản ghi ảo (NewId) phát sinh từ giao diện onchange chưa lưu DB
            if not isinstance(move.id, int):
                continue
            # Trigger đồng bộ ngày xuất Hóa đơn GTGT lên E2 khi thanh toán hoàn tất sau khi đã có ngày xuất
            if move.th_payment_status in ('paid', 'over_payment') and move.th_vat_invoice_date and not move.th_invoice_date_synced:
                if move.th_vat_invoice_type == 'issued':
                    move._th_trigger_sync_vat_invoice_to_e2()

    def write(self, vals):
        # Kiểm tra context để tránh vòng lặp vô tận
        if self._context.get('th_sync_vat'):
            return super(AccountMove, self).write(vals)

        # Lưu giá trị cũ trước khi ghi đè
        old_data = {move.id: {'date': move.th_vat_invoice_date, 'type': move.th_vat_invoice_type} for move in self}
        res = super(AccountMove, self).write(vals)

        for move in self:
            # CHỈ ÁP DỤNG VỚI HÓA ĐƠN TỪ SÀN TMĐT (ecm_type có giá trị)
            if not move.ecm_type:
                continue

            # Trường hợp 1: Nếu trường “Hóa đơn GTGT” có giá trị là “Từ chối” -> Ưu tiên đồng bộ trạng thái "Từ chối" và lý do
            if 'th_vat_invoice_type' in vals and vals.get('th_vat_invoice_type') == 'rejected':
                move.with_context(th_sync_vat=True).sudo().write({'th_invoice_date_synced': False})
                move._th_trigger_sync_vat_invoice_to_e2(status_override='rejected')
            elif 'th_rejection_reason' in vals and move.th_vat_invoice_type == 'rejected':
                move._th_trigger_sync_vat_invoice_to_e2(status_override='rejected')

            # Trường hợp 2: Nếu sửa ngày thành rỗng (mà không phải đang từ chối) -> đồng bộ trạng thái “Nháp”
            elif 'th_vat_invoice_date' in vals and not vals.get('th_vat_invoice_date') and old_data.get(move.id, {}).get('date'):
                move.with_context(th_sync_vat=True).sudo().write({'th_invoice_date_synced': False})
                move._th_trigger_sync_vat_invoice_to_e2(status_override='draft')

            # Trường hợp 3: Chuyển sang "Điều chỉnh" -> đồng bộ trạng thái “Nháp” (draft)
            elif 'th_vat_invoice_type' in vals and vals.get('th_vat_invoice_type') == 'adjusted':
                move.with_context(th_sync_vat=True).sudo().write({'th_invoice_date_synced': False})
                move._th_trigger_sync_vat_invoice_to_e2(status_override='draft')

            # Trường hợp 4: Chuyển sang "Đã phát hành" hoặc cập nhật ngày khi đang là "Đã phát hành" -> Đồng bộ completed
            elif ('th_vat_invoice_type' in vals and vals.get('th_vat_invoice_type') == 'issued') or \
                 ('th_vat_invoice_date' in vals and vals.get('th_vat_invoice_date') and move.th_vat_invoice_type == 'issued'):
                move.with_context(th_sync_vat=True).sudo().write({'th_invoice_date_synced': False})
                if move.th_payment_status in ('paid', 'over_payment') and move.th_vat_invoice_date:
                    move._th_trigger_sync_vat_invoice_to_e2(status_override='completed')

        return res

    def _th_trigger_sync_vat_invoice_to_e2(self, status_override=None):
        """
        Trigger đồng bộ ngày xuất hóa đơn GTGT lên E2.
        status_override: Nếu có giá trị, sẽ dùng làm trạng thái gửi đi thay vì mặc định 'completed'.
        """
        for move in self:
            # Chỉ xử lý hóa đơn bán (out_invoice) và hóa đơn từ sàn TMĐT
            if move.move_type != 'out_invoice' or not move.ecm_type:
                continue

            # Kiểm tra đơn hàng liên quan
            sale_order = self.env['sale.order'].search(
                [('invoice_ids', 'in', move.ids)], limit=1
            )
            if not sale_order or not sale_order.ecm_type or not sale_order.th_order_vmc_id:
                continue

            # Xác định trạng thái đồng bộ
            sync_status = status_override or "completed"

            # Nếu là mặc định (completed) thì phải thỏa mãn điều kiện paid + có ngày
            if not status_override:
                if move.th_payment_status not in ('paid', 'over_payment') or not move.th_vat_invoice_date or move.th_invoice_date_synced:
                    continue

            payload = {
                "order_sambala_id": sale_order.id,
                "status": sync_status
            }
            if sync_status == 'rejected':
                payload["rejection_reason"] = move.th_rejection_reason or ""

            # Gọi API đồng bộ lên E2
            self._th_call_api_sync_vat_invoice_to_e2(move, sale_order, payload)

    def _th_call_api_sync_vat_invoice_to_e2(self, move, sale_order, payload):
        """
        Gọi API /api/v1/invoice/update_status lên E2.
        """
        url = ""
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
                    'th_system_source': 'Sambala',
                    'th_system_target': 'E2',
                    'th_method': 'POST',
                    'th_endpoint': '/api/v1/invoice/update_status',
                })
                return False

            headers = {
                "api-key": th_api.th_api_key,
                "username": th_api.th_user_api,
                "Content-Type": "application/json"
            }

            url = f"{th_api.th_url_api}{th_api.th_api_root}/invoice/update_status"

            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()

            res_json = None
            try:
                res_json = response.json()
            except Exception:
                pass

            if isinstance(res_json, dict) and res_json.get('state') == 'error':
                error_msg = res_json.get('message', 'Lỗi không xác định từ E2')
                self.env['th.log.api'].create({
                    'state': 'error',
                    'th_model': 'account.move',
                    'th_description': f'E2 trả về thất bại: {error_msg}',
                    'th_input_data': str(payload),
                    'th_function_call': '_th_call_api_sync_vat_invoice_to_e2',
                    'th_record_id': move.id,
                    'th_system_source': 'Sambala',
                    'th_system_target': 'E2',
                    'th_method': 'POST',
                    'th_endpoint': '/api/v1/invoice/update_status',
                    'th_url': url,
                })
                return False

            move.with_context(th_sync_vat=True).sudo().write({'th_invoice_date_synced': True})

            self.env['th.log.api'].create({
                'state': 'success',
                'th_model': 'account.move',
                'th_description': f'Đồng bộ ngày xuất hóa đơn lên E2 thành công. order_e2_id: {sale_order.th_order_vmc_id}',
                'th_input_data': str(payload),
                'th_function_call': '_th_call_api_sync_vat_invoice_to_e2',
                'th_record_id': move.id,
            })
            return True

        except requests.exceptions.RequestException as e:
            self.env['th.log.api'].create({
                'state': 'error',
                'th_model': 'account.move',
                'th_description': f'Lỗi gọi API đồng bộ ngày xuất hóa đơn lên E2: {str(e)}',
                'th_input_data': str(payload),
                'th_function_call': '_th_call_api_sync_vat_invoice_to_e2',
                'th_record_id': move.id,
                'th_system_source': 'Sambala',
                'th_system_target': 'E2',
                'th_method': 'POST',
                'th_endpoint': '/api/v1/invoice/update_status',
                'th_url': url,
            })
            return False
        except Exception as e:
            self.env['th.log.api'].create({
                'state': 'error',
                'th_model': 'account.move',
                'th_description': f'Lỗi hệ thống khi đồng bộ ngày xuất hóa đơn lên E2: {str(e)}',
                'th_input_data': str(payload),
                'th_function_call': '_th_call_api_sync_vat_invoice_to_e2',
                'th_record_id': move.id,
                'th_system_source': 'Sambala',
                'th_system_target': 'E2',
                'th_method': 'POST',
                'th_endpoint': '/api/v1/invoice/update_status',
                'th_url': url,
            })
            return False
