# Ví dụ: Trong một file Python của module Odoo đang xử lý
from odoo import models, api
import requests
import json
import logging

_logger = logging.getLogger(__name__)

class PaymentTransaction(models.TransientModel):
    _name = 'payment.transaction.handler'
    _description = 'Xử lý giao dịch thanh toán gửi đến Odoo'

    # Phương thức sẽ được thực thi bởi Queue Job Worker
    # Thường nên có decorator @api.model
    @api.model
    def send_result_to_odoo(self, result_payload):
        """
        Gửi payload kết quả thanh toán đến Odoo.
        """
        # Lưu ý: Các biến môi trường và cấu hình (web.base.url) nên được lấy bên trong hàm này
        # để đảm bảo tính độc lập của Job.

        try:
            # 1. Lấy URL của Odoo (tham số cấu hình hệ thống)
            # Dùng self.env để truy cập các Model của Odoo
            api_url = f"{self.env['ir.config_parameter'].sudo().get_param('web.base.url')}/transaction/processing"

            _logger.info("Bắt đầu gửi dữ liệu thanh toán đến Odoo API: %s", api_url)

            # 2. Gửi dữ liệu đến Odoo
            resp = requests.post(api_url, json=result_payload, timeout=60)
            resp.raise_for_status() # Báo lỗi nếu mã trạng thái là 4xx hoặc 5xx

            _logger.info("Gửi dữ liệu đến Odoo thành công. Trạng thái HTTP: %s", resp.status_code)
            # Bạn có thể xử lý thêm logic ở đây (ví dụ: cập nhật trạng thái log)

        except requests.exceptions.RequestException as e:
            _logger.error("Lỗi khi gửi dữ liệu đến Odoo: %s", e)
            # Khi một exception được raise, Queue Job sẽ ghi nhận job thất bại 
            # và có thể thử lại nếu được cấu hình.
            raise e
        except Exception as e:
            _logger.error("Lỗi không xác định trong job: %s", e)
            raise e
