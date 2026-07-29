from odoo import models, api
import logging

_logger = logging.getLogger(__name__)

class VacuumHelper(models.Model):
    _name = 'vacuum.helper'

    def clean_model_by_batch(self, model_name):
        """ Xóa dữ liệu transient model """
        model_cls = self.env[model_name]
        batch_size = 500
        records = model_cls.search([], limit=batch_size)

        while records:
            records.unlink()
            self.env.cr.commit()  # Commit thay đổi vào DB

            # Giải phóng bộ nhớ sau mỗi lần xử lý batch
            records = None
            self.env.flush()

            # Tìm batch tiếp theo nếu có
            records = model_cls.search([], limit=batch_size, offset=len(records))

    @api.model
    def _vacuum_transient_models(self):
        """Xóa tất cả bản ghi transient models bằng queue_job."""
        # Duyệt qua tất cả các model trong Odoo
        for model_name, model_cls in self.env.registry.models.items():
            # Kiểm tra xem model có phải là transient model không
            if getattr(model_cls, '_transient', False):
                _logger.info(f"[Vacuum] Queuing cleanup for transient model: {model_name}")
                # Đưa vào queue job để xử lý
                self.env['vacuum.helper'].sudo().with_delay(priority=20).clean_model_by_batch(model_name)
