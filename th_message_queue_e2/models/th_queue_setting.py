from odoo import models, fields, api
import pika
import threading
import logging

from odoo.exceptions import UserError
from ..dependencies import restart_consumer_thread, stop_connect_thread

_logger = logging.getLogger(__name__)


class THQueueSetting(models.Model):
    _inherit = "th.queue.setting"

    def write(self, vals):
        res = super().write(vals)

        watched = ['th_status']
        if any(k in vals for k in watched):
            for record in self:
                _logger.info(f"⚠️ MQ config {record.id} changed. Delaying restart by 1 second.")

                def _safe_restart(config_id=record.id):
                    try:
                        from ..dependencies import restart_consumer_thread
                        _logger.info(f"🔁 Restarting consumer thread for config_id={config_id}")
                        restart_consumer_thread(config_id)
                    except Exception:
                        _logger.exception(f"❌ Failed to restart consumer thread for config_id={config_id}")

                threading.Timer(1.0, _safe_restart).start()

        return res

    def th_stop_connect(self):
        """
        Dừng consumer cho các record đã chọn.
        """
        _logger.info(f"User requested to STOP consumer(s) for config IDs: {self.ids}")
        stopped_count = 0
        for record in self:
            record.th_status = 'cancel'

    def th_start_connect(self):
        """
        Start consumer cho các record đã chọn.
        """
        _logger.info(f"User requested to START consumer(s) for config IDs: {self.ids}")
        for record in self:
            # status nên bật thành “connect” để consumer chạy
            record.th_status = 'connect'




