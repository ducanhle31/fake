from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)

class RevenueHandoverWizard(models.TransientModel):
    _name = 'th.revenue.handover.wizard'
    _description = 'Wizard chọn dữ liệu phân bổ'

    name = fields.Char(string="Tên đợt bàn giao", required=True)
    th_sender_unit_id = fields.Many2one('th.origin', string='Đơn vị chuyển tiền', required=True)
    th_receiver_unit_id = fields.Many2one('th.origin', string='Đơn vị nhận tiền', required=True)
    th_amount = fields.Monetary('Số tiền bàn giao', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', string='Tiền tệ', default=lambda self: self.env.ref('base.VND'),
                                  readonly=True)
    note = fields.Text(string="Mô tả")
    handover_date = fields.Datetime(string="Thời gian bàn giao", default=fields.Datetime.now)
    th_move_line_ids = fields.Many2many(
        'th.account.move.line',
        string='Chi tiết bàn giao'
    )
    th_revenue_allocation_id = fields.Many2one(
        'th.revenue.allocation',
        string='Đợt phân bổ',
        required=True,
        readonly=True
    )

    # Tính tổng số tiền bàn giao từ các chi tiết
    @api.onchange('th_move_line_ids')
    def _onchange_handover_account_move_line(self):
        total_amount = sum(line.th_credit for line in self.th_move_line_ids)
        self.th_amount = total_amount

    # Lưu thông tin bàn giao vào bảng th.hand.over.money
    def action_confirm_handover(self):
        total_amount = sum(self.th_move_line_ids.mapped('th_credit'))

        handover = self.env['th.hand.over.money'].create({
            'name': self.name,
            'th_sender_unit_id': self.th_sender_unit_id.id,
            'th_receiver_unit_id': self.th_receiver_unit_id.id,
            'th_amount': total_amount,
            'currency_id': self.currency_id.id,
            'note': self.note,
            'handover_date': self.handover_date,
            'th_revenue_allocation_id': self.th_revenue_allocation_id.id,
        })

        self.th_move_line_ids.write({
            'th_handover_id': handover.id
        })



