from odoo import fields, models, api, _


class ThHandOverMoney(models.Model):
    _name = 'th.hand.over.money'
    _description = 'Bàn giao tiền'


    name = fields.Char('Tên', required=True)

    th_sender_unit_id = fields.Many2one(
        'th.origin',
        string='Đơn vị chuyển tiền',
        required=True
    )

    th_receiver_unit_id = fields.Many2one(
        'th.origin',
        string='Đơn vị nhận tiền',
        required=True
    )

    th_origin_id = fields.Many2one(
        'th.origin',
        string='Trường',
    )

    th_amount = fields.Monetary(
        'Số tiền bàn giao',
        currency_field='currency_id',
        required=True
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        default=lambda self: self.env.ref('base.VND'),
        readonly=True
    )

    handover_date = fields.Datetime(
        string='Thời gian',
        default=fields.Datetime.now,
        required=True
    )

    note = fields.Text('Mô tả')

    th_handover_account_move_line_ids = fields.One2many(
        'th.account.move.line',
        'th_handover_id',
        string="Chi tiết bàn giao tiền"
    )

    th_revenue_allocation_id = fields.Many2one(
        'th.revenue.allocation',
        string='Đợt phân bổ',
        index=True
    )


