# -*- coding: utf-8 -*-
from odoo import api, models

class CalendarEvent(models.Model):
    """Kế thừa lịch họp để liên kết tự động tới bản đánh giá th.appraisal.appraisal"""
    _inherit = 'calendar.event'

    @api.model_create_multi
    def create(self, vals_list):
        """Khi tạo cuộc họp có liên kết đến th.appraisal.appraisal, tự động gán vào th_meeting_ids."""
        events = super().create(vals_list)
        for event in events.filtered(lambda e: e.res_model == 'th.appraisal.appraisal'):
            appraisal = self.env['th.appraisal.appraisal'].browse(event.res_id)
            if appraisal.exists():
                # Lý do gọi sudo(): Cho phép nhân viên/quản lý cập nhật danh sách cuộc họp của bản đánh giá mà không bị lỗi phân quyền
                appraisal.sudo().write({
                    'th_meeting_ids': [(4, event.id)],
                })
        return events
