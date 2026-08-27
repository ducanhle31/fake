from odoo import models, fields
from ..dependencies import send_to_rabbitmq, _logger
from datetime import datetime, date
import json

class TuitionPeriod(models.Model):
    _inherit = 'th.tuition.period'

    def _log_api(self, state, description, input_data, function_name):
        def _json_default(o):
            if isinstance(o, (datetime, date)):
                return o.isoformat()
            return str(o)
        return self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': json.dumps(input_data, default=_json_default, ensure_ascii=False),
            'th_function_call': function_name,
            'is_log_fast_api': True,
        })

    def action_sync_b2c_from_period(self):
        tickets_ids = self.th_tuition_ticket_ids

        if tickets_ids:
            for ticket in tickets_ids:
                try:
                    create_log = self._log_api(
                        state="success",
                        description="Send message Tuition Period",
                        input_data=ticket,
                        function_name="create",
                    )
                except Exception as e:
                    _logger.warning(f"[TuitionPeriod] Log MQ failed: {e}")
                    create_log = False

                headers = {
                    "model": "th.tuition.ticket",
                    "source": "sambala_to_b2c",
                    "reply_to": "queue.reply",
                    "id_log": create_log.id
                }

                subject_data = []
                total_number_of_credits = 0
                for subject in ticket.th_subject_ids:
                    subject_data.append({
                        "th_subject": subject.name,
                        "th_subject_code": subject.subject_code,
                        "th_number_of_credits": subject.number_of_credits
                    })
                    total_number_of_credits += subject.number_of_credits
                body = {
                    "action": "create",
                    "data": {
                        "th_ticket_code": "SRM.HP" + ticket.name_id_sequence,
                        "th_tuition_ticket_id": ticket.id,
                        "th_student_name": ticket.th_student_name,
                        "th_student_code": ticket.th_student_code,
                        "th_class": ticket.th_class,
                        "th_qr_code": ticket.sale_order_ids.invoice_ids.th_qr_code_invoice.decode('utf-8') if ticket.sale_order_ids.invoice_ids.th_qr_code_invoice else "",
                        "th_origin_id": ticket.th_origin_id.name,
                        "th_fee_status": ticket.th_fee_status,
                        "created_by": ticket.create_uid.name,
                        "th_total_amount": ticket.th_quantity * ticket.th_amount,
                        "th_total_number_of_credits": total_number_of_credits,
                        "created_at": fields.Datetime.to_string(ticket.create_date),
                        "th_start_paying_tuition": fields.Date.to_string(ticket.th_tuition_period_id.th_start_date),
                        "th_end_paying_tuition": fields.Date.to_string(ticket.th_tuition_period_id.th_end_date),
                        "th_tuition_period": self.name,
                        "th_subject_ids": subject_data
                    }
                }

                send_to_rabbitmq(
                    payload=body,
                    queue="queue.data_sync",
                    th_type_queue="b2c",
                    headers=headers
                )
                create_log.write({
                    "th_input_data": json.dumps(
                        {"headers": headers, "body": body},
                        ensure_ascii=False
                    )
                })
            self.message_post(body="Đã đồng bộ B2C thông tin các phiếu học phí.")

class TuitionTicket(models.Model):
    _inherit = 'th.tuition.ticket'

    def _log_api(self, state, description, input_data, function_name):
        def _json_default(o):
            if isinstance(o, (datetime, date)):
                return o.isoformat()
            return str(o)
        return self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': json.dumps(input_data, default=_json_default, ensure_ascii=False),
            'th_function_call': function_name,
            'is_log_fast_api': True,
        })

    def action_sync_b2c_from_ticket(self):
        try:
            create_log = self._log_api(
                state="success",
                description="Send message Tuition Ticket",
                input_data=self,
                function_name="create",
            )
        except Exception as e:
            _logger.warning(f"[TuitionTicket] Log MQ failed: {e}")
            create_log = False

        headers = {
            "model": "th.tuition.ticket",
            "source": "sambala_to_b2c",
            "reply_to": "queue.reply",
            "id_log": create_log.id
        }

        subject_data = []
        total_number_of_credits = 0
        for subject in self.th_subject_ids:
            subject_data.append({
                "th_subject": subject.name,
                "th_subject_code": subject.subject_code,
                "th_number_of_credits": subject.number_of_credits
            })
            total_number_of_credits += subject.number_of_credits
        body = {
            "action": "create",
            "data": {
                "th_ticket_code": "SRM.HP" + self.name_id_sequence,
                "th_tuition_self_id": self.id,
                "th_student_name": self.th_student_name,
                "th_student_code": self.th_student_code,
                "th_class": self.th_class,
                "th_qr_code": self.sale_order_ids.invoice_ids.th_qr_code_invoice.decode('utf-8')
                                if self.sale_order_ids.invoice_ids.th_qr_code_invoice else "",
                "th_origin_id": self.th_origin_id.name,
                "th_fee_status": self.th_fee_status,
                "created_by": self.create_uid.name,
                "th_total_amount": self.th_quantity * self.th_amount,
                "th_total_number_of_credits": total_number_of_credits,
                "created_at": fields.Datetime.to_string(self.create_date),
                "th_start_paying_tuition": fields.Date.to_string(self.th_tuition_period_id.th_start_date),
                "th_end_paying_tuition": fields.Date.to_string(self.th_tuition_period_id.th_end_date),
                "th_tuition_period": self.th_tuition_period_id.name,
                "th_subject_ids": subject_data
            }
        }
        send_to_rabbitmq(
            payload=body,
            queue="queue.data_sync",
            th_type_queue="b2c",
            headers=headers
        )
        create_log.write({
            "th_input_data": json.dumps(
                {"headers": headers, "body": body},
                ensure_ascii=False
            )
        })
        self.message_post(body="Đã đồng bộ B2C thông tin phiếu học phí.")