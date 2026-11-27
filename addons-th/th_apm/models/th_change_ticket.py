from odoo import models, fields, api


class ThChangeTicket(models.Model):
    _name = 'th.change.ticket'
    _description = 'Phiếu yêu cầu đổi hàng'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    sale_order_id = fields.Many2one('sale.order', string='Mã đơn hàng', ondelete='cascade')
    partner_id = fields.Many2one('res.partner', string='Khách hàng', related='sale_order_id.partner_id')

    th_phone = fields.Char(string='Số điện thoại', related='partner_id.phone')
    th_new_product_ids = fields.Many2many('product.product', string='Sản phẩm mới')
    th_reason = fields.Text(string='Lý do yêu cầu')
    th_reason_reject = fields.Text(string='Lý do từ chối', tracking=True)

    th_image_attachment_ids = fields.Many2many('ir.attachment', 'th_change_ticket_image_rel', 'ticket_id',
                                               'attachment_id', string='Ảnh minh chứng')
    th_video_attachment_ids = fields.Many2many('ir.attachment', 'th_change_ticket_video_rel', 'ticket_id',
                                               'attachment_id', string='Video minh chứng')

    th_user_id = fields.Many2one('res.users', string='Người chăm sóc', tracking=True)
    th_request_date = fields.Date(string='Ngày yêu cầu')
    th_state = fields.Selection([
        ('draft', 'Yêu cầu'),
        ('approved', 'Chấp nhận đổi hàng'),
        ('completed', 'Đổi hàng'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái', default='draft', tracking=True)
    th_refund_code = fields.Char(string='Mã đổi hàng')
