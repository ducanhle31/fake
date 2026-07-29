from . import services
import json
import pika,ssl
import logging
import threading
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def send_to_rabbitmq(self, payload: dict, queue, th_type_queue, headers=None):
    try:
        configs = self.env['th.queue.setting'].sudo().search([
            ('th_type_queue', '=', th_type_queue)
        ], limit=1)

        if not configs:
            raise ValueError(f"No MQ config found for type '{th_type_queue}'")
        credentials = pika.PlainCredentials(configs.th_username, configs.th_password)
        if configs.th_port == 5671:
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            conn_params = pika.ConnectionParameters(
                host=configs.th_host,
                port=configs.th_port,
                virtual_host=configs.th_vhost,
                credentials=credentials,
                ssl_options=pika.SSLOptions(context, configs.th_host),

            )
        elif configs.th_port == 5672:
            conn_params = pika.ConnectionParameters(
                host=configs.th_host,
                port=int(configs.th_port),
                virtual_host=configs.th_vhost,
                credentials=credentials,
                heartbeat=30,
            )
        with pika.BlockingConnection(conn_params) as conn:
            channel = conn.channel()

            channel.queue_declare(queue=queue, durable=True)
            channel.basic_publish(
                exchange='',
                routing_key=queue,
                properties=pika.BasicProperties(headers=headers),
                body=json.dumps(payload),
            )

            print(f"✅ Sent to queue [{queue}]: {payload}")

    except Exception as e:
        print(f"❌ Error sending to RabbitMQ: {e}")


_thread_lock = threading.RLock()
def _thread_name(config_id: int) -> str:
    return f"th-mq-consumer-{config_id}"

def _find_consumer_thread(config_id: int) -> threading.Thread | None:
    name = _thread_name(config_id)
    for t in threading.enumerate():
        if t.name == name:
            return t
    return None

def start_consumer_thread(config_id: int) -> threading.Thread | None:
    """
    Khởi động consumer cho config_id nếu chưa chạy.
    Trả về Thread nếu đã/đang chạy; None nếu lỗi.
    """
    with _thread_lock:
        existing = _find_consumer_thread(config_id)
        if existing and existing.is_alive():
            _logger.info(f"ℹ️ Consumer thread already running for config_id={config_id}")
            return existing

        stop_event = threading.Event()

        def run():
            try:
                services.consumer.start_rabbit_consumer(stop_event, config_id)
            except Exception:
                _logger.exception(f"Error in consumer thread for config_id={config_id}")

        t = threading.Thread(target=run, name=_thread_name(config_id), daemon=True)
        t.stop_event = stop_event
        t.start()
        _logger.info(f"✅ Started RabbitMQ consumer thread for config_id={config_id}")
        return t

def stop_consumer_thread(config_id: int, timeout: float = 5.0) -> bool:
    """
    Dừng consumer nếu đang chạy. Trả về True nếu dừng (hoặc không còn chạy),
    False nếu không dừng được trong timeout.
    """
    with _thread_lock:
        t = _find_consumer_thread(config_id)
        if not t:
            _logger.info(f"ℹ️ No running consumer thread for config_id={config_id}")
            return True

        stop_event = getattr(t, "stop_event", None)
        if isinstance(stop_event, threading.Event):
            stop_event.set()
        else:
            _logger.warning(f"⚠️ Thread has no stop_event for config_id={config_id}")

        t.join(timeout=timeout)
        if t.is_alive():
            _logger.warning(f"⏳ Consumer thread did not stop within {timeout}s for config_id={config_id}")
            return False

        _logger.info(f"🛑 Stopped RabbitMQ consumer thread for config_id={config_id}")
        return True

def restart_consumer_thread(config_id: int) -> None:
    _logger.info(f"🔁 Restarting RabbitMQ consumer thread for config_id={config_id}")
    try:
        stop_consumer_thread(config_id)
    finally:
        start_consumer_thread(config_id)

def start_consumer(config_id: int) -> None:
    _logger.info(f"🔁 Restarting RabbitMQ consumer thread for config_id={config_id}")
    start_consumer_thread(config_id)

def stop_connect_thread(config_id):
    """
    Tìm và gửi tín hiệu dừng cho luồng consumer dựa trên config_id.
    """
    _logger.info(f"🔁 Restarting RabbitMQ consumer thread for config_id={config_id}")
    stop_consumer_thread(config_id)



def start_all_consumer_threads():
    from .context import get_env
    env, _ = get_env()
    configs = env['th.queue.setting'].sudo().search([('th_status', '=', 'connect')])
    for config in configs:
        restart_consumer_thread(config.id)

