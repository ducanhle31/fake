from odoo import fields, models, api, _
from odoo.exceptions import UserError
from datetime import date, datetime, time
from pytz import timezone


def th_is_working_hour(user_timezone):
    now = datetime.now().astimezone(timezone(user_timezone or 'Asia/Ho_Chi_Minh')).replace(tzinfo=None)
    weekday = now.weekday()  # Thứ hai = 0, chủ nhật = 6
    current_time = now.time()

    # Giờ hành chính: Thứ 2 - Thứ 5: 08:00 - 18:00
    if weekday in range(0, 5):
        return time(8, 0) <= current_time <= time(18, 0)

    # Thứ 7: Chỉ tính giờ hành chính đến 13:00
    elif weekday == 5:
        return time(8, 0) <= current_time <= time(13, 0)

    return False


class ThReceiptExpenditureBook(models.Model):
    _name = 'th.receipt.expenditure.book'
    _description = 'Sổ thu chi'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'
    _sql_constraints = [
        ('unique_name', 'unique(name)', 'Tên phiếu vừa tạo đã bị trùng, vui lòng đổi tên khác!')
    ]

    name = fields.Char(string="Mã thu chi",
                       default='Mới',
                       copy=False,
                       required=True)
    th_payment_type = fields.Selection([('inbound', 'Thu'),
                                        ('outbound', 'Chi')],
                                       string='Loại phiếu',
                                       required=True,
                                       tracking=True)
    th_is_internal = fields.Boolean(string='Giao dịch nội bộ',
                                    default=False,
                                    tracking=True)
    th_no_invoice = fields.Boolean(string='Không hóa đơn',
                                   default=False)
    th_account_move_id = fields.Many2one('account.move',
                                         string="Mã hóa đơn",
                                         domain=[('move_type', 'in',
                                                  ('out_invoice', 'in_invoice', 'out_receipt',
                                                   'in_receipt', 'out_refund', 'in_refund')),
                                                 ('state', '=', 'posted')],
                                         tracking=True)
    th_reference_invoice = fields.Char(string="Mã tham chiếu hóa đơn", readonly=True, index=True, related='th_account_move_id.th_reference_invoice')
    th_accounting_date = fields.Date(string="Ngày thanh toán",
                                     required=True,
                                     tracking=True)
    th_bill_date = fields.Date(string="Ngày chứng từ",
                               default=date.today(),
                               tracking=True)
    th_account_journal_id = fields.Many2one('account.journal',
                                            string="Sổ nhật ký",
                                            domain=lambda self: [('type', 'in', ('cash', 'bank')),
                                                                 ('journal_group_ids.th_user_ids', 'in',
                                                                  self.env.user.id)],
                                            required=True,
                                            tracking=True)
    th_amount = fields.Float(string="Giá trị",
                             tracking=True)
    th_description = fields.Char(string="Diễn giải",
                                 tracking=True)
    th_link_state = fields.Boolean(string="Trạng thái liên kết",
                                   default=True,
                                   tracking=True)
    th_company_id = fields.Many2one('res.company',
                                    required=True,
                                    default=lambda self: self.env.company.id,
                                    string="Công ty")
    th_payment_method = fields.Selection([('bank', 'Thủ công'),
                                          ('onepay', 'Onepay'), ('vnpay', 'VNpay'), ('momo', 'Momo'),
                                          ('cod', 'COD')],
                                         string="Phương thức thanh toán")

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('threbs') or 'Mới'
        type = 'STC'
        vals['name'] = f'{type}{vals["name"]}'
        # Trường hợp tạo STC không có mã hóa đơn
        if vals.get('th_account_move_id') == False:
            vals['th_no_invoice'] = True
            vals['th_link_state'] = False
            vals['th_is_internal'] = False
        res = super(ThReceiptExpenditureBook, self).create(vals)
        return res

    # Ngăn xoá phiếu khi đã liên kết
    def unlink(self):
        for record in self:
            if record.th_link_state == True:
                raise UserError(
                    'Không thể xóa phiếu ở trạng thái Đã liên kết. Vui lòng hủy liên kết phiếu trước khi thực hiện xóa phiếu!')
            return super().unlink()

    def write(self, vals):
        # Trường hợp sửa STC không có mã hóa đơn
        if vals.get('th_account_move_id') == False:
            vals['th_is_internal'] = False
        res = super(ThReceiptExpenditureBook, self).write(vals)
        return res

    # Nút liên kết với hủy liên kết
    def action_change_link_state(self):
        if self.th_account_move_id.state not in ('posted', 'cancel'):
            raise UserError('Vui lòng Xác nhận hóa đơn ở trạng thái Đã vào sổ trước khi liên kết!')
        if self.th_link_state == False:
            self.th_link_state = True
        else:
            self.th_link_state = False

    # Nút chuyển sang Hóa đơn liên kết
    def th_action_view_account_move(self):
        view_form_id = self.env.ref('account.view_move_form').id
        return {
            'name': 'Hóa đơn',
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'account.move',
            'view_id': view_form_id,
            'res_id': self.th_account_move_id.id,
            'target': 'self',
        }

    # Onchange đánh dấu giao dịch nội bộ và loại phiếu
    @api.onchange('th_account_move_id')
    def _onchange_th_is_internal_and_th_payment_type(self):
        for record in self:
            # Check hóa đơn nội bộ
            if record.th_account_move_id.th_internal_move_type:
                record.th_is_internal = True
            else:
                record.th_is_internal = False
            # Check loại hóa đơn
            if record.th_account_move_id.move_type in ('out_invoice', 'in_refund', 'out_receipt'):
                record.th_payment_type = 'inbound'
            elif record.th_account_move_id.move_type in ('in_invoice', 'out_refund', 'in_receipt'):
                record.th_payment_type = 'outbound'

    @api.constrains('th_account_move_id')
    def th_check_non_posted_invoice(self):
        for rec in self:
            if rec.th_account_move_id.state == 'draft':
                raise UserError(("Hóa đơn '%s' đang ở trạng thái dự thảo, "
                                 "vui lòng xác nhận trước khi tạo Sổ thu chi cho hóa đơn này!") % (
                                    rec.th_account_move_id.name))
            elif rec.th_account_move_id.state == 'cancel':
                raise UserError(("Hóa đơn '%s' đã bị hủy, vui lòng không tạo Sổ thu chi cho hóa đơn này!") % (
                    rec.th_account_move_id.name))

    # Nút liên kết hàng loạt
    def th_multiple_link_state_action(self):
        if th_is_working_hour(self.env.user.tz):
            raise UserError(
                "Chức năng này chỉ được phép thực hiện ngoài giờ hành chính.\n\n"
                "Giờ hành chính:\n"
                "  • Thứ Hai đến Thứ Sáu: 08:00 - 18:00\n"
                "  • Thứ Bảy: 08:00 - 13:00\n\n"
                "Vui lòng thao tác \"ngoài\" khung thời gian trên."
            )
        for rec in self:
            if rec.th_account_move_id:
                if rec.th_account_move_id.state not in ('posted', 'cancel'):
                    raise UserError('Vui lòng Xác nhận hóa đơn ở trạng thái Đã vào sổ trước khi liên kết!')
                if rec.th_link_state == False:
                    rec.th_link_state = True
                else:
                    return
            else:
                raise UserError("Vui lòng bổ sung mã hóa đơn cho phiếu thu chi trước khi thực hiện liên kết!")

    # Nút hủy liên kết hàng loạt
    def th_multiple_unlink_state_action(self):
        if th_is_working_hour(self.env.user.tz):
            raise UserError(
                "Chức năng này chỉ được phép thực hiện ngoài giờ hành chính.\n\n"
                "Giờ hành chính:\n"
                "  • Thứ Hai đến Thứ Sáu: 08:00 - 18:00\n"
                "  • Thứ Bảy: 08:00 - 13:00\n\n"
                "Vui lòng thao tác \"ngoài\" khung thời gian trên."
            )
        for rec in self:
            if rec.th_account_move_id:
                if rec.th_account_move_id.state not in ('posted', 'cancel'):
                    raise UserError('Vui lòng Xác nhận hóa đơn ở trạng thái Đã vào sổ trước khi hủy liên kết!')
                if rec.th_link_state == True:
                    rec.th_link_state = False
                else:
                    return
            else:
                raise UserError("Vui lòng bổ sung mã hóa đơn cho phiếu thu chi trước khi thực hiện hủy liên kết!")
