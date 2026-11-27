from odoo import models, fields

class ReasonRefuseWizard(models.TransientModel):
    _name = "th.reason.refuse.wizard"
    _description = "Popup cho điền lý do từ chối mẫu"

    reason = fields.Char(string="Lý do từ chối", store=True)

    # Hàm cập nhật lý do từ chối mẫu
    def action_update_reason(self):
        self.ensure_one()
        # Cập nhật trạng thái mẫu
        template = self.env["th.zns.template"].browse(
            self.env.context.get("template_id")
        )
        template.write({"reason_refuse": self.reason, "state": "refused"})
        # Từ chối phê duyệt mẫu
        template_approval = template.th_zns_template_approval_ids.filtered(
            lambda r: r.user_id.id == self._uid
        )
        template_approval.write({"th_is_approved": False})
        msg = "Mẫu tin %s đã bị từ chối với lý do: %s" % (template.name, self.reason)
        self.env["bus.bus"]._sendone(
            template.create_uid.partner_id,
            "simple_notification",
            {
                "title": "Thông báo",
                "message": msg,
                "sticky": False,
                "warning": False,
            },
        )
