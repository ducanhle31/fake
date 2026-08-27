from . import models
from . import services
import threading
import logging
from .dependencies import start_all_consumer_threads

_logger = logging.getLogger(__name__)


# def start_consumer_thread():
#     try:
#         thread = threading.Thread(target=start_all_consumer_threads, daemon=True)
#         thread.start()
#         _logger.info("RabbitMQ consumer thread started.")
#     except Exception as e:
#         _logger.error(f"Failed to start consumer thread: {e}")
#
# start_consumer_thread()

