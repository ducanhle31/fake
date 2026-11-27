import xmlrpc

from odoo import fields, models, api, _
from markupsafe import Markup
from datetime import date
from datetime import datetime

from odoo.exceptions import ValidationError


class DuplicateLeadNotifyB2b(models.TransientModel):
    _name = 'th.duplicate.lead.notify.wr.b2b'
    _description = 'Duplicate Lead Notifications'

    new_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội khiếu nại")
    th_description = fields.Text(string="Mô tả")

    # Gửi khiếu nại b2b
    def th_send_noti_b2b(self):
        self.ensure_one()
        new_lead = self.new_lead_id
        if not new_lead:
            raise ValidationError(_("Không tìm thấy thông tin cơ hội khiếu nại!"))

        lead_id = self.env['crm.lead']

        # 1. Ưu tiên tìm cơ hội gốc thắng từ bảng lịch sử kiểm tra trùng
        history = self.env['th.duplicate.check.history'].sudo().search([
            ('th_lead_samp_id_old', '=', new_lead.id),
            ('th_lead_samp_id_new', '!=', False)
        ], order='id desc', limit=1)

        if history and history.th_lead_samp_id_new and not history.th_lead_samp_id_new.th_is_a_duplicate_opportunity:
            lead_id = history.th_lead_samp_id_new
        else:
            # Kiểm tra trường hợp lưu chiều ngược (nếu có)
            history_rev = self.env['th.duplicate.check.history'].sudo().search([
                ('th_lead_samp_id_new', '=', new_lead.id),
                ('th_lead_samp_id_old', '!=', False)
            ], order='id desc', limit=1)
            if history_rev and history_rev.th_lead_samp_id_old and not history_rev.th_lead_samp_id_old.th_is_a_duplicate_opportunity:
                lead_id = history_rev.th_lead_samp_id_old

        # 2. Nếu trong lịch sử chưa có, fallback tìm trực tiếp trên crm.lead
        if not lead_id:
            domain = [
                ('id', '!=', new_lead.id),
                ('th_is_a_duplicate_opportunity', '=', False)
            ]
            if new_lead.th_origin_id:
                domain.append(('th_origin_id', '=', new_lead.th_origin_id.id))
            if new_lead.partner_id:
                domain.append(('partner_id', '=', new_lead.partner_id.id))

            candidates = self.env['crm.lead'].sudo().search(domain, order='id asc')

            # Nếu không tìm thấy theo partner_id (có thể do trùng SĐT nhưng khác bản ghi res.partner)
            phone = new_lead.phone or new_lead.mobile
            if not candidates and phone:
                phone_domain = [
                    ('id', '!=', new_lead.id),
                    ('th_is_a_duplicate_opportunity', '=', False),
                    '|', ('phone', '=', phone), ('mobile', '=', phone)
                ]
                if new_lead.th_origin_id:
                    phone_domain.append(('th_origin_id', '=', new_lead.th_origin_id.id))
                candidates = self.env['crm.lead'].sudo().search(phone_domain, order='id asc')

            if candidates:
                # Ưu tiên cơ hội chưa đóng / chưa chốt (nếu có), nếu tất cả đều đóng/thắng thì vẫn lấy để admin phân xử
                open_candidates = candidates.filtered(lambda d: not d.stage_id.is_won and not d.th_is_close_lead)
                lead_id = open_candidates[-1] if open_candidates else candidates[-1]

        # 3. Nếu vẫn không tìm thấy cơ hội gốc thì cảnh báo rõ ràng
        if not lead_id:
            raise ValidationError(_("Không tìm thấy cơ hội gốc tương ứng để gửi khiếu nại! Vui lòng liên hệ quản trị viên để kiểm tra."))

        # 4. Cập nhật mô tả khiếu nại cho cơ hội gốc
        user_name = self.create_uid.name or self.env.user.name
        new_note = f"Cơ hội {new_lead.name} của {user_name} yêu cầu check trùng với mô tả:\n{self.th_description or ''}"
        old_des = lead_id.th_duplicate_description
        if old_des:
            des = Markup(f"{old_des}\n\n{new_note}")
        else:
            des = Markup(new_note)

        # 5. Ghi nhận trạng thái 'need_handle', ngày khiếu nại và nhả cờ lưu kho (th_storage=False)
        lead_id.sudo().with_context(crm_create=True).write({
            'th_duplicate_description': des,
            'th_duplicate_date': fields.Date.today(),
            'th_duplicate_type': 'need_handle',
            'th_storage': False,
        })

        # 6. Gán người khiếu nại trên cơ hội B2B để nhận thông báo khi phân xử xong
        new_lead.sudo().with_context(crm_create=True).write({
            'th_user_complaints': self.env.uid,
        })

        # 7. Cập nhật hoặc tạo mới bản ghi lịch sử kiểm tra trùng
        hist_records = self.env['th.duplicate.check.history'].sudo().search([
            ('th_lead_samp_id_old', '=', new_lead.id),
            ('th_lead_samp_id_new', '=', lead_id.id)
        ])
        if hist_records:
            hist_records.write({'th_duplicate_type': 'need_handle'})
        else:
            self.env['th.duplicate.check.history'].sudo().create({
                'th_name_lead_lose': new_lead.name,
                'th_lead_samp_id_old': new_lead.id,
                'th_lead_samp_id_new': lead_id.id,
                'th_duplicate_type': 'need_handle',
                'th_description': self.th_description,
                'user_id': self.env.uid,
            })

        # 8. Bắn thông báo UI thành công và ghi log chatter
        msg = _("Đã gửi yêu cầu khiếu nại trùng cơ hội thành công!")
        self.env['bus.bus']._sendone(
            self.env.user.partner_id,
            "simple_notification",
            {
                "title": _("Thành công"),
                "message": msg,
                'sticky': True,
                "warning": False
            }
        )
        new_lead.sudo().with_context(crm_create=True).message_post(body=msg)
        return {'type': 'ir.actions.act_window_close'}
