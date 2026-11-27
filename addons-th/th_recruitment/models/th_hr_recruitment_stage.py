# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class ThHrRecruitmentStage(models.Model):
    _inherit = 'hr.recruitment.stage'
    
    # Checkbox để bật/tắt tự động gửi email
    th_auto_send_email = fields.Boolean(
        string='Tự động gửi email',
        default=False,
        help="Nếu được chọn, hệ thống sẽ tự động gửi email sử dụng template khi ứng viên chuyển sang giai đoạn này. "
             "Nếu không chọn, email sẽ không được gửi tự động."
    )
    
    @api.onchange('template_id')
    def _onchange_template_id(self):
        """Nếu chọn template thì tắt th_auto_send_email"""
        if self.template_id:
            self.th_auto_send_email = False
    
    # @api.onchange('th_auto_send_email')
    # def _onchange_th_auto_send_email(self):
    #     """Cảnh báo khi tắt tự động gửi email nhưng vẫn có template"""
    #     if not self.th_auto_send_email and self.template_id:
    #         return {
    #             'warning': {
    #                 'title': _('Cảnh báo'),
    #                 'message': _('Bạn đã tắt tự động gửi email nhưng vẫn có template được cấu hình. '
    #                            'Email sẽ không được gửi tự động khi ứng viên chuyển sang giai đoạn này.')
    #             }
    #         }
