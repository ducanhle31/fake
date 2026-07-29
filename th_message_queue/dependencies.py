import threading
import logging
import json
import pika

_logger = logging.getLogger(__name__)


_consumer_threads = {}


def send_to_rabbitmq(payload: dict, queue, th_type_queue, headers=None):
    from .context import get_env
    env, _ = get_env()
    try:
        configs = env['th.queue.setting'].sudo().search([('th_type_queue', '=', th_type_queue)])
        conn_params = pika.ConnectionParameters(
            host=configs.th_host,
            port=configs.th_port,
            virtual_host=configs.th_vhost,
            credentials=pika.PlainCredentials(configs.th_username, configs.th_password)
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
