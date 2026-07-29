# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ApprovalRequest(models.Model):
    _inherit = 'th.custom.approval.request'

    th_asset_requests = fields.Many2one(
        'th.asset.allocation',
        string="Cấp phát tài sản", ondelete="cascade"
    )

    def action_change_maintenance(self):
        for record in self:
            if record.th_asset_requests:
                raise ValidationError('Đã có cấp phiếu phát tài sản')

            if self.env.user not in record.th_approver_ids.th_user_id:
                raise ValidationError('Phải là người phê duyệt')

            # Chuyển sang cấp phát tài sản
            request_maintenance = self.env['th.asset.allocation'].create({
                'th_request_owner_id': record.th_request_owner_id.id,
                'th_category_asset': record.th_category_id.name,
                'th_sector': record.th_sector_id.name,
                'th_product_info': record.th_reason
            })

            record.th_asset_requests = request_maintenance.id

            record.message_post(
                body=f"<b>Yêu cầu cấp phát tài sản đã được tạo:</b> {record.name}",
                subtype_xmlid="mail.mt_note"
            )
