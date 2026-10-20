from odoo import models, fields, api
from ..dependencies import send_to_rabbitmq, _logger
from datetime import datetime
import json


class ProductCategory(models.Model):
    _inherit = "product.category"

    def _log_api_mq(self, state, description, input_data, function_name, th_record_id):
        return self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': json.dumps(input_data, ensure_ascii=False),
            'th_function_call': function_name,
            'is_log_fast_api': True,
            'th_record_id': th_record_id,
        })

    def write(self, values):
        res = super(ProductCategory, self).write(values)

        if self._context.get("th_test_import"):
            return res

        if not any(f in values for f in ["name", "parent_id", "categ_type"]):
            return res

        try:
            create_log = self._log_api_mq(
                state="",
                description="Send message Product Category",
                input_data=values,
                function_name="WriteProductCategory",
                th_record_id=self.id
            )
        except Exception as e:
            _logger.warning(f"[ProductCategory] Log MQ failed: {e}")
            create_log = False

        for rec in self:
            headers = {
                "model": "product.category",
                "source": "sambala_to_e2",
                "reply_to": "queue.reply",
                "id_log": create_log.id if create_log else 0,
            }
            body = {
                "action": "update",
                "data": {
                    "categ_sambala_id": rec.id,
                    "categ_name_sambala": rec.name,
                    "categ_parent_id_sambala": rec.parent_id.id,
                    "type_of_categ": rec.categ_type,

                },
            }

            try:
                send_to_rabbitmq(
                    payload=body,
                    queue="queue.data_sync",
                    th_type_queue="e2",
                    headers=headers,
                    self=self
                )
            except Exception as e:
                _logger.error(f"[ProductCategory] MQ send failed: {e}")

        # Ghi chi tiết vào log (sau khi gửi xong tất cả)
        if create_log:
            try:
                create_log.th_input_data = json.dumps(
                    {"headers": headers, "body": body}, ensure_ascii=False
                )
            except Exception as e:
                _logger.warning(f"[ProductCategory] Cannot write log detail: {e}")

        return res

    @api.model_create_multi
    def create(self, values_list):
        recs = super(ProductCategory, self).create(values_list)
        apm_module_id = self.env.ref("th_setup_parameters.th_apm_module").id
        is_test_import = self._context.get("th_test_import", False)

        create_log = self._log_api_mq(
            state="",
            description="send message Product Category",
            input_data=values_list,
            function_name="CreateProductCategory",
            th_record_id=self.id
        )

        # Lọc trước cho gọn
        to_sync = recs.filtered(lambda r: not is_test_import and apm_module_id in r.th_module_ids.ids)

        for rec in to_sync:
            headers = {
                "model": "product.category",
                "source": "sambala_to_e2",
                "reply_to": "queue.reply",
                "id_log": create_log.id,
            }
            body = {
                "action": "create",
                "data": {
                    "categ_sambala_id": rec.id,
                    "categ_name_sambala": rec.name,
                    "categ_parent_id_sambala": rec.parent_id.id,
                    "type_of_categ": rec.categ_type,
                },
            }

            send_to_rabbitmq(
                payload=body,
                queue="queue.data_sync",
                th_type_queue="e2",
                headers=headers,
                self=self
            )

            # Ghi chi tiết request vào log (JSON)
            create_log.write({
                "th_input_data": json.dumps(
                    {"headers": headers, "body": body},
                    ensure_ascii=False
                )
            })

        return recs

    def unlink(self):
        """
        Gọi API xóa danh mục sản phẩm trên hệ thống 2E trước khi xóa trong Odoo.
        """
        rec = super().unlink()
        create_log = self._log_api_mq(
            state="",
            description="send message Product Category",
            input_data="Xóa danh mục sản phẩm",
            function_name="unlink message",
            th_record_id=self.id

        )
        headers = {
            "model": "product.category",
            "source": "sambala_to_e2",
            "reply_to": "queue.reply",
            "id_log": create_log.id,
        }
        body = {
            "action": "delete",
            "data": {
                "categ_sambala_id": self.id,

            },
        }

        send_to_rabbitmq(
            payload=body,
            queue="queue.data_sync",
            th_type_queue="e2",
            headers=headers,
            self=self
        )
        create_log.write({
            "th_input_data": json.dumps(
                {"headers": headers, "body": body},
                ensure_ascii=False
            )
        })
        return rec

    @api.model
    def th_process_reply_queue_categ(self, message):

        try:
            # Parse the message as JSON
            data = json.loads(message)
            data = data.get("data")

            if data:
                categ_sambala_id = data.get("categ_sambala_id")
                product_categ_id = data.get("product_categ")

                if not categ_sambala_id:
                    _logger.warning("Message missing 'categ_sambala_id'.")
                    return

                # Search for the category by the 'categ_sambala_id'
                record = self.env["product.category"].search([("id", "=", categ_sambala_id)], limit=1)

                if record and product_categ_id:
                    vals = {"th_2e_id": product_categ_id}
                    record.with_context(th_sync=True).write(vals)
                    _logger.info(f"Product category {categ_sambala_id} updated with 'th_2e_id' {product_categ_id}.")
                self._update_logs(data, categ_sambala_id)



        except json.JSONDecodeError:
            _logger.error(f"Unable to decode JSON from message: {message}")
        except Exception as e:
            _logger.error(f"Error processing product.category message: {e}", exc_info=True)


    def _update_logs(self, data_reply, record_id):
        """
        :param data_reply: The data received in the message
        :param record_id: The ID of the record that was processed
        """
        id_log = getattr(data_reply, "id_log", None) or data_reply.get("id_log")

        if not id_log:
            _logger.warning(f"Log ID missing in data: {data_reply}")
            return

        logs = self.env['th.log.api'].search([('id', '=', id_log)])
        if logs:
            logs.write({
                'th_description': data_reply['message'],
                'state': data_reply['status'],
            })
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                "simple_notification",
                {
                    "title": "Thông báo",
                    "message": data_reply['message'],
                    "sticky": False,
                    "warning": False
                }
            )
            _logger.info(f"Log entry updated for record ID {record_id} with state 'success'.")
        else:
            _logger.warning(f"Log entry not found for ID {id_log}.")


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def _log_api_mq(self, state, description, input_data, function_name, th_record_id):
        return self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': json.dumps(input_data, ensure_ascii=False),
            'th_function_call': function_name,
            'is_log_message_queue': True,
            'th_record_id': th_record_id
        })

    def write(self, values):
        """
        Cập nhật sản phẩm lên hệ thống 2E khi có thay đổi.
        """
        rec = super(ProductTemplate, self).write(values)
        if not self._context.get('th_sync', False):
            log_rec = self._log_api_mq(
                state="",
                description=f"Product Template",
                function_name="WriteProductTemplate",
                input_data=values,
                th_record_id=self.id
            )
            ref = self.env.ref
            ORI_VSTEP_ID = ref('th_setup_parameters.th_origin_vstep').id
            ORI_VMC_ID = ref('th_setup_parameters.th_origin_vmc').id

            SEND_HEADERS = {
                "model": "product.template",
                "source": "sambala_to_e2",
                "reply_to": "queue.reply",
                "id_log": log_rec.id,

            }

            def _format_preorder(preorder):
                return preorder.strftime("%m/%d/%Y %H:%M:%S") if isinstance(preorder, datetime) else ""

            def _send_to_rabbitmq(action, data):

                headers = {**SEND_HEADERS, "id_log": log_rec.id}

                try:
                    send_to_rabbitmq(
                        payload={"action": action, "data": data},
                        queue="queue.data_sync",
                        th_type_queue="e2",
                        headers=headers,
                        self=self
                    )
                    # cập nhật log thành công
                    log_rec.write({
                        "th_input_data": json.dumps({"headers": headers, "body": {"action": action, "data": data}},
                                                    ensure_ascii=False)
                    })
                except Exception as e:
                    # cập nhật log thất bại
                    log_rec.write({
                        "th_description": f"{action} Product Template Error: {str(e)}"
                    })

            for res in self:
                is_vstep = res.th_origin_id.id == ORI_VSTEP_ID
                product_type = "vmc" if res.th_origin_id.id == ORI_VMC_ID else "vstep"

                data = {
                    "categ_sambala_id": res.categ_id.id if res.categ_id else None,
                    "product_sambala_id": res.id,
                    "type": res.type,
                    "default_code": res.default_code or "",
                    "name": res.name,
                    "course_display_name": res.th_marketing_display_name or "",
                    "list_price": res.list_price or 0,
                    "sale_ok": res.sale_ok,
                    "purchase_ok": res.purchase_ok,
                    "state": "no_public",
                    "preorder": _format_preorder(res.preorder) if res.preorder else "",
                    "is_approved": True,
                    "active": res.active,
                    "product_type": product_type,
                    "product_pro_sambala_id": res.product_variant_id.id if res.product_variant_id else None,
                }

                if is_vstep:
                    data.update({
                        "introductory_course_ids": res.th_introductory_courses_ids.ids if res.th_introductory_courses_ids else [],
                        "is_entrance_test": res.th_type_product_vstep == "test",
                        "is_combo_vstep": res.th_type_product_vstep in ("combo", "combo_service"),
                        "combo_type": res.th_type_product_vstep if getattr(res, 'th_type_product_vstep', None) == "combo_service" else "",
                    })
                    if res.th_study_time:
                        data.update({
                            "study_time": res.th_study_time
                        })
                    if res.th_slot_vstep_ids:
                        data["slot"] = [{
                            "slot_sambala_id": slot.id,
                            "name": slot.name,
                            "product_sambala_ids": slot.th_product_vstep_ids.ids
                        } for slot in res.th_slot_vstep_ids]
                    if res.th_stage_vstep_ids:
                        data["stage"] = [{
                            "stage_sambala_id": stage.id,
                            "name": stage.name,
                            "slot_sambala_ids": stage.th_slot_ids.ids
                        } for stage in res.th_stage_vstep_ids]
                if res.th_e2_product_temp_id and not self._context.get('th_test_import',
                                                                       False) and res.th_e2_product_temp_id and not self._context.get(
                        'th_sync', False):
                    _send_to_rabbitmq("update", data)
                elif res.default_code and not self._context.get('th_test_import',
                                                                False) and not res.th_e2_product_temp_id:
                    _send_to_rabbitmq("create", data)

        return rec

    def unlink(self):
        """
        Gọi API xóa sản phẩm trên hệ thống 2E trước khi xóa trong Odoo.
        """
        rec = super().unlink()
        create_log = self._log_api_mq(
            state="",
            description="send message Product ",
            input_data="Xóa sản phẩm",
            function_name="unlink",
            th_record_id=self.id,

        )
        headers = {
            "model": "product.template",
            "source": "sambala_to_e2",
            "reply_to": "queue.reply",
            "id_log": create_log.id,
        }
        body = {
            "action": "delete",
            "data": {
                "product_sambala_id": self.id,

            },
        }

        send_to_rabbitmq(
            payload=body,
            queue="queue.data_sync",
            th_type_queue="e2",
            headers=headers,
            self=self
        )
        create_log.write({
            "th_input_data": json.dumps(
                {"headers": headers, "body": body},
                ensure_ascii=False
            )
        })
        return rec


    @api.model
    def th_process_reply_queue_product(self, message):

        try:
            data = json.loads(message)
            data = data.get("data")

            if data:
                record = self.env["product.template"].search(
                    [("id", "=", data["product_sambala_id"])], limit=1
                )
                if record:
                    self._update_product_record(record, data)
                    record.message_post(body=data["message"])
                self._update_logs(data, data["product_sambala_id"])

        except Exception as e:
            _logger.error(f"Error processing product.template message: {e}", exc_info=True)

    @api.model
    def _update_product_record(self, record, product):
        """Cập nhật thông tin cho product.template"""
        changes = {}
        if record.th_e2_product_temp_id != product['th_product_id']:
            changes["th_e2_product_temp_id"] = product['th_product_id']
        if record.product_variant_id and record.product_variant_id.th_e2_product_pro_id != product['th_product_pro_id']:
            record.product_variant_id.with_context(th_sync=True).write({
                "th_e2_product_pro_id": product['th_product_pro_id']
            })

        if changes:
            record.with_context(th_sync=True).write(changes)

    def _update_logs(self, data_reply, record_id):
        """
        Updates the log for the processed record.

        :param data_reply: The data received in the message.
        :param record_id: The ID of the record that was processed.
        """
        id_log = getattr(data_reply, "id_log", None) or data_reply.get("id_log")

        if not id_log:
            _logger.warning(f"Log ID missing in data: {data_reply}")
            return

        # Search for the corresponding log entry
        logs = self.env['th.log.api'].search([('id', '=', id_log)])
        if logs:
            logs.sudo().write({
                'th_description': data_reply['message'],
                'state': data_reply['status'],
            })
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                "simple_notification",
                {
                    "title": "Thông báo",
                    "message": data_reply['message'],
                    "sticky": False,
                    "warning": False
                }
            )
            _logger.info(f"Log entry updated for record ID {record_id} with state 'success'.")
        else:
            _logger.warning(f"Log entry not found for ID {id_log}.")
