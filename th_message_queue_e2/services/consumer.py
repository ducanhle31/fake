import pika, ssl
import time
import json
import logging
from odoo import api, SUPERUSER_ID
import odoo
from ..context import get_env
context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

_logger = logging.getLogger(__name__)



def start_rabbit_consumer(stop_event, config_id):
    env, _ = get_env()
    connection = channel = None

    while not stop_event.is_set():

        try:
            configs = env['th.queue.setting'].sudo().search(
                [('id', '=', config_id),('th_status', '=', 'connect')], limit=1
            )
            if not configs:
                _logger.error("MQ config not found!")
                return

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

            connection = pika.BlockingConnection(conn_params)
            channel = connection.channel()
            channel.basic_qos(prefetch_count=getattr(configs, 'th_prefetch', 1))

            channel.queue_declare('queue.reply', durable=True)
            channel.queue_declare('queue.dlq', durable=True)

            _logger.info("MQ Consumer connected to queue.reply + queue.dlq")
            print(connection)
            # =============== STOP HELPER ==================
            def stop_now(ch=None):
                stop_event.set()
                try:
                    if ch:
                        ch.stop_consuming()
                except:
                    pass

            # =============== CALLBACK REPLY ==================
            def callback_reply(ch, method, properties, body):
                msg = body.decode()

                # Nếu nhận STOP → dừng ngay
                if msg.strip() == "STOP":
                    _logger.info("[REPLY] STOP received → stopping consumer")
                    return stop_now(ch)

                try:
                    env2, _ = get_env()
                    header = properties.headers or {}
                    model = header.get('model')

                    if model == 'product.category':
                        time.sleep(2)
                        env2['product.category'].sudo().th_process_reply_queue_categ(msg)

                    elif model == 'product.template':
                        time.sleep(3)
                        env2['product.template'].sudo().th_process_reply_queue_product(msg)

                    env2.cr.commit()

                except Exception as e:
                    _logger.error(f"[REPLY] Error: {e}")

            # =============== CALLBACK DLQ ==================
            def callback_dlq(ch, method, properties, body):
                msg = body.decode()

                if msg.strip() == "STOP":
                    _logger.info("[DLQ] STOP received → stopping consumer")
                    return stop_now(ch)

                try:
                    env2, _ = get_env()
                    data = json.loads(msg)

                    log_id = data.get("log_id")
                    payload_raw = data.get("payload")
                    payload = json.loads(payload_raw) if payload_raw else {}
                    payload_data = payload.get("data", {})

                    log_rec = env2['th.log.api'].sudo().search([('id', '=', log_id)], limit=1)
                    if not log_rec:
                        _logger.error(f"[DLQ] Log record not found: {log_id}")
                        return

                    log_rec.sudo().write({
                        'th_description': msg,
                        'state': 'error',
                    })
                    env2.cr.commit()

                except Exception as e:
                    _logger.error(f"[DLQ] Error: {e}")

            # đăng ký consumer
            channel.basic_consume('queue.reply', callback_reply, auto_ack=True)
            channel.basic_consume('queue.dlq', callback_dlq, auto_ack=True)

            _logger.info("Listening...")

            # ====== Loop chính – kiểm tra stop_event liên tục ======
            while not stop_event.is_set():
                connection.process_data_events(time_limit=1)

                # dừng nếu admin tắt queue
                configs.invalidate_cache()
            # nếu stop_event được set → thoát
            stop_now(channel)

        except Exception as e:
            if stop_event.is_set():
                break
            _logger.error(f"[ERROR] {e} – retry in 5s...")
            time.sleep(5)

        finally:
            try:
                if connection and connection.is_open:
                    connection.close()
            except:
                pass

    _logger.info("MQ consumer stopped completely.")

