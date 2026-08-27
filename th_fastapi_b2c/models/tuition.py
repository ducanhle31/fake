import json
import html
import logging
from odoo import models, fields

_logger = logging.getLogger(__name__)

class TuitionTicket(models.Model):
    _name = "th.tuition.ticket"
    _inherit = ["th.tuition.ticket", "th.b2b.sync.mixin"]

    th_is_sync_b2c = fields.Boolean(string='Đã đồng bộ', default=False, copy=False, tracking=True)

    def _th_is_b2c_sync_enabled(self):
        """Kiem tra co bat dong bo B2C tu dong hay khong.

        True  -> write/unlink tu dong goi API B2C cap nhat
        False -> chi dong bo khi user bam nut thu cong

        Doc tu ir.config_parameter key 'th.b2c.realtime.mode.all',
        cache tren cursor de tranh query lap lai trong cung request.
        """
        cr = self.env.cr
        cache_key = '_th_realtime_mode_b2c_all'
        if not hasattr(cr, cache_key):
            param_sudo = self.env['ir.config_parameter'].sudo()
            val = param_sudo.get_param('th.b2c.realtime.mode.all')
            setattr(cr, cache_key, bool(val and val not in ('0', 'False', 'false')))
        return getattr(cr, cache_key)

    def write(self, vals):
        """
        Cập nhật phiếu đã đồng bộ trên hệ thống B2C khi có thay đổi các trường cần thiết.
        """
        res = super(TuitionTicket, self).write(vals)
        if self._context.get('skip_b2c_update') or not self._th_is_b2c_sync_enabled():
            return res
        b2c_fields = {
            'th_student_code',
            'th_class',
            'th_invoice_id',
            'th_qr_code',
            'th_origin_id',
            'th_major_id',
            'th_fee_status',
            'th_quantity',
            'th_amount',
            'th_subject_ids',
            'th_tuition_period_id',
        }
        if not b2c_fields.intersection(vals.keys()):
            return res
        for rec in self.filtered(lambda r: r.th_is_sync_b2c):
            data = rec._prepare_b2c_data()
            rec.update_ticket_b2c(data)
        return res

    def _prepare_b2c_data(self):
        self.ensure_one()
        subject_data = []
        total_number_of_credits = 0
        for subject in self.th_subject_ids:
            subject_data.append({
                "th_subject": subject.name or '',
                "th_subject_code": subject.subject_code or '',
                "th_number_of_credits": subject.number_of_credits or 0
            })
            total_number_of_credits += (subject.number_of_credits or 0)
        return {
            "th_ticket_code": "SRM.HP" + (self.name_id_sequence or ''),
            "th_tuition_ticket_id": self.id,
            "th_student_code": self.th_student_code or '',
            "th_student_name": self.th_student_name or (self.th_partner_id.name if self.th_partner_id else '') or '',
            "th_student_email": self.th_partner_email or '',
            "th_student_phone": self.th_partner_phone or '',
            "th_class": self.th_class or '',
            "th_qr_code": self.th_qr_code.decode('utf-8') if self.th_qr_code else '',
            "th_origin_id": self.th_origin_id.name or '',
            "th_major_id": self.th_major_id.name or '',
            "th_major": self.th_major_id.name or '',
            "th_fee_status": self.th_fee_status or '',
            "created_by": self.create_uid.name or '',
            "th_total_amount": (self.th_quantity or 0) * (self.th_amount or 0),
            "th_total_number_of_credits": total_number_of_credits,
            "created_at": fields.Datetime.to_string(self.create_date) if self.create_date else '',
            "th_start_paying_tuition": fields.Date.to_string(self.th_tuition_period_id.th_start_date) if self.th_tuition_period_id and self.th_tuition_period_id.th_start_date else '',
            "th_end_paying_tuition": fields.Date.to_string(self.th_tuition_period_id.th_end_date) if self.th_tuition_period_id and self.th_tuition_period_id.th_end_date else '',
            "th_tuition_period": self.th_tuition_period_id.name or '',
            "th_subject_ids": subject_data
        }

    def unlink(self):
        if self._th_is_b2c_sync_enabled():
            th_ticket_codes = []
            for rec in self:
                if rec.th_is_sync_b2c:
                    th_ticket_codes.append("SRM.HP" + rec.name_id_sequence)
            if th_ticket_codes:
                self.unlink_ticket_b2c({"th_ticket_codes": th_ticket_codes})
        return super(TuitionTicket, self).unlink()

    def action_sync_b2c_from_ticket(self):
        # Hàm ấn nút "Đồng bộ B2C"
        if self.th_is_sync_b2c:
            return
        data = self._prepare_b2c_data()
        # POST can list, _prepare_b2c_data tra ve dict nen boc trong list
        self.create_ticket_b2c([data])

    def create_ticket_b2c(self, data):
        """
        Hàm tạo phiếu học phí đến B2C thông qua API từ giao diện phiếu.
        """
        th_api, headers = self._th_get_api_config(th_type="b2c")
        url = f"{th_api.th_url_api}{th_api.th_api_root}/tuitionticket"
        res = self._th_call_api(
            'POST',
            url,
            data,
            'action_sync_b2c_from_ticket',
            headers,
            success_msg="Đồng bộ phiếu học phí thành công!"
        )
        self.with_context(skip_b2c_update=True).write({'th_is_sync_b2c': True})
        return res

    def update_ticket_b2c(self, data):
        """
        Hàm cập nhật nhiều phiếu học phí B2C thông qua API từ giao diện phiếu.
        """
        th_api, headers = self._th_get_api_config(th_type="b2c")
        url = f"{th_api.th_url_api}{th_api.th_api_root}/tuitionticket"
        return self._th_call_api(
            'PUT',
            url,
            data,
            'write',
            headers,
            success_msg="Đồng bộ cập nhật phiếu học phí thành công!"
        )

    def unlink_ticket_b2c(self, data):
        """
        Hàm xóa nhiều phiếu học phí B2C thông qua API từ giao diện phiếu.
        """
        th_api, headers = self._th_get_api_config(th_type="b2c")
        url = f"{th_api.th_url_api}{th_api.th_api_root}/tuitionticket"
        return self._th_call_api(
            'DELETE',
            url,
            data,
            'unlink',
            headers,
            success_msg="Xóa phiếu học phí thành công!"
        )


class TuitionPeriod(models.Model):
    _name = "th.tuition.period"
    _inherit = ["th.tuition.period", "th.b2b.sync.mixin"]

    def action_sync_b2c_from_period(self):
        ticket_ids = self.th_tuition_ticket_ids
        if ticket_ids:
            data = []
            for ticket in ticket_ids:
                subject_data = []
                total_number_of_credits = 0
                for subject in ticket.th_subject_ids:
                    subject_data.append({
                        "th_subject": subject.name or '',
                        "th_subject_code": subject.subject_code or '',
                        "th_number_of_credits": subject.number_of_credits or 0
                    })
                    total_number_of_credits += (subject.number_of_credits or 0)
                data.append({
                    "th_ticket_code": "SRM.HP" + (ticket.name_id_sequence or ''),
                    "th_tuition_ticket_id": ticket.id,
                    "th_student_code": ticket.th_student_code or '',
                    "th_student_name": ticket.th_student_name or (ticket.th_partner_id.name if ticket.th_partner_id else '') or '',
                    "th_student_email": ticket.th_partner_email or '',
                    "th_student_phone": ticket.th_partner_phone or '',
                    "th_class": ticket.th_class or '',
                    "th_qr_code": ticket.th_qr_code.decode('utf-8') if ticket.th_qr_code else '',
                    "th_origin_id": ticket.th_origin_id.name or '',
                    "th_major_id": ticket.th_major_id.name or '',
                    "th_major": ticket.th_major_id.name or '',
                    "th_fee_status": ticket.th_fee_status or '',
                    "created_by": ticket.create_uid.name or '',
                    "th_total_amount": (ticket.th_quantity or 0) * (ticket.th_amount or 0),
                    "th_total_number_of_credits": total_number_of_credits,
                    "created_at": fields.Datetime.to_string(ticket.create_date) if ticket.create_date else '',
                    "th_start_paying_tuition": fields.Date.to_string(ticket.th_tuition_period_id.th_start_date) if ticket.th_tuition_period_id and ticket.th_tuition_period_id.th_start_date else '',
                    "th_end_paying_tuition": fields.Date.to_string(ticket.th_tuition_period_id.th_end_date) if ticket.th_tuition_period_id and ticket.th_tuition_period_id.th_end_date else '',
                    "th_tuition_period": ticket.th_tuition_period_id.name or '',
                    "th_subject_ids": subject_data
                })
            result = self.create_ticket_b2c(data)
            if result and isinstance(result, list):
                success_items = [r for r in result if isinstance(r, dict) and r.get('status') == 'success']
                failed_items = [r for r in result if isinstance(r, dict) and r.get('status') == 'error']

                success_ticket_ids = [r.get('th_tuition_ticket_id') for r in success_items if r.get('th_tuition_ticket_id')]
                if success_ticket_ids:
                    self.env['th.tuition.ticket'].browse(success_ticket_ids).with_context(skip_b2c_update=True).write({'th_is_sync_b2c': True})

                msg = f"Đã hoàn thành đồng bộ B2C:\n- Thành công: {len(success_items)}/{len(data)} phiếu\n- Thất bại: {len(failed_items)}/{len(data)} phiếu"
                if failed_items:
                    fail_details = "<br/>".join([f"• Phiếu SRM.HP{f.get('th_tuition_ticket_id', '')}: {f.get('message', '')}" for f in failed_items])
                    msg = f"{msg}<br/><br/><b>Chi tiết các phiếu lỗi:</b><br/>{fail_details}"
                self.message_post(body=msg)
            elif result and (isinstance(result, dict) and (result.get('status') == 'success' or result.get('status_code') == 200)):
                msg = f"Đã đồng bộ {len(ticket_ids)} phiếu học phí sang B2C thành công!"
                self.message_post(body=msg)
                ticket_ids.with_context(skip_b2c_update=True).write({'th_is_sync_b2c': True})
            else:
                msg = "Đồng bộ phiếu học phí sang B2C thất bại hoặc có lỗi từ server API."
                self.message_post(body=msg)

    def create_ticket_b2c(self, data):
        """
        Hàm đồng bộ phiếu học phí đến B2C thông qua API từ giao diện đợt.
        """
        th_api, headers = self._th_get_api_config(th_type="b2c")
        url = f"{th_api.th_url_api}{th_api.th_api_root}/tuitionticket"
        return self._th_call_api(
            'POST',
            url,
            data,
            'action_sync_b2c_from_period',
            headers,
            success_msg="Đồng bộ phiếu học phí thành công!"
        )
