# -*- coding: utf-8 -*-
import re

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date, datetime, time
from pytz import timezone
from psycopg2.extras import execute_values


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


class AccountMove(models.Model):
    _inherit = 'account.move'

    th_account_payment_id = fields.Many2one('th.account.payment',
                                            string='Thu chi theo hoá đơn')
    th_internal_transfer_id = fields.Many2one('th.internal.transfer',
                                              string='Chuyển quỹ nội bộ')
    th_receipt_expenditure_book_ids = fields.One2many('th.receipt.expenditure.book',
                                                      'th_account_move_id',
                                                      string='Sổ thu chi')
    th_internal_move_type = fields.Selection([('out_internal', 'Hóa đơn thu nội bộ'),
                                              ('in_internal', 'Hóa đơn chi nội bộ')],
                                             string="Phân loại nội bộ")
    payment_state = fields.Selection(selection_add=[('over_payment', 'Thanh toán dư')],
                                     ondelete={'over_payment': 'cascade'},
                                     tracking=False)
    th_amount_excess = fields.Monetary(string="Số tiền trả thừa",
                                       compute='_compute_amount_excess_and_final_payment_date',
                                       store=True,
                                       precompute=False)
    partner_shipping_id = fields.Many2one(string="Địa chỉ giao hàng",
                                          tracking=True)
    invoice_date = fields.Date(default=fields.Date.today(),
                               string="Ngày tạo hóa đơn")
    invoice_date_due = fields.Date(string="Ngày hoàn tất thanh toán",
                                   compute='_compute_invoice_date_due',
                                   store=True,
                                   states={'draft': [('readonly', False)]},
                                   index=True,
                                   copy=False)
    th_final_payment_date = fields.Date(string="Ngày thanh toán",
                                        compute='_compute_amount_excess_and_final_payment_date',
                                        store=True,
                                        precompute=False)
    th_payment_status = fields.Selection([('not_paid', 'Chưa thanh toán'),
                                          ('partial', 'Thanh toán một phần'),
                                          ('paid', 'Thanh toán đầy đủ'),
                                          ('over_payment', 'Thanh toán dư')],
                                         string="Trạng thái thu chi",
                                         compute='_compute_th_payment_status',
                                         store=True,
                                         precompute=False,
                                         tracking=True)
    th_receipt_count = fields.Integer(string="Số phiếu thu liên kết",
                                      compute='_compute_th_receipt_count',
                                      store=True)

    th_origin_id = fields.Many2one('th.origin', string="Đơn vị sử dụng")

    th_vat_invoice_type = fields.Selection([
        ('completed', 'Đã phát hành'),
        ('rejected', 'Từ chối'),
        ('draft', 'Điều chỉnh')
    ], string="Hóa đơn GTGT")
    th_vat_invoice_date = fields.Date(string="Ngày xuất HĐ GTGT")
    th_rejection_reason = fields.Char(string="Lý do từ chối")

    @api.constrains('th_vat_invoice_type', 'th_rejection_reason')
    def _check_th_rejection_reason(self):
        for record in self:
            if record.th_vat_invoice_type == 'rejected' and not record.th_rejection_reason:
                raise UserError("Vui lòng nhập 'Lý do từ chối' khi chọn trạng thái 'Từ chối'!")

    @api.onchange('th_vat_invoice_type')
    def _onchange_th_vat_invoice_type(self):
        if self.th_vat_invoice_type == 'rejected':
            self.th_vat_invoice_date = False
        else:
            self.th_rejection_reason = False

    th_request_invoice = fields.Boolean(string="Yêu cầu xuất hóa đơn")
    th_vat_type = fields.Selection([
        ('personal', 'Cá nhân'),
        ('company', 'Công ty')
    ], string="Loại VAT")
    th_buyer_name = fields.Char(string="Họ tên Người mua")
    th_company_name = fields.Char(string="Tên công ty")
    th_vat_number = fields.Char(string="Mã số thuế")
    th_budget_unit_code = fields.Char(string="Mã đơn vị quan hệ ngân sách")
    th_company_address = fields.Char(string="Địa chỉ công ty")
    th_personal_address = fields.Char(string="Địa chỉ cá nhân")
    th_invoice_email = fields.Char(string="Email nhận hóa đơn")
    th_phone_number = fields.Char(string="Số điện thoại")
    th_citizen_id = fields.Char(string="Số căn cước công dân")
    th_vat_payment_method = fields.Selection([
        ('cod', 'COD'),
        ('e-wallet', 'Ví điện tử'),
        ('banking', 'Chuyển khoản')
    ], string="Hình thức thanh toán")

    th_mail_invoice = fields.Boolean("Gửi email kế toán")
    th_payment_method = fields.Selection([('bank', 'Thủ công'),
                                          ('onepay', 'Onepay'), ('vnpay', 'VNpay'),('momo', 'Momo')],
                                         string="Phương thức thanh toán")
    th_tax = fields.Char(string="Thuế",
                         related='partner_id.vat')
    th_company = fields.Char(string="Công ty",
                             related='partner_id.th_company')
    th_address_company = fields.Char(string="Địa chỉ công ty",
                                     related='partner_id.th_address_company')

    th_journal_id = fields.Many2one('account.journal', string="Sổ nhật ký")
    th_reference_invoice = fields.Char(string="Mã tham chiếu hóa đơn", readonly=True, index=True)

    th_withdraw_status = fields.Selection(
        selection=[
            ("full_withdrawn", "Đã rút toàn bộ tiền"),
            ("partial_withdrawn", "Đã rút một phần tiền"),
        ],
        string="Trạng thái rút",
    )

    th_invoice_sync_status = fields.Char(
        string="Trạng thái đồng bộ xuất hóa đơn",
        copy=False,
        help="Trạng thái đồng bộ xuất hóa đơn từ E2/Sàn TMDT. "
             "VD: 'completed' = đã xuất hóa đơn."
    )

    th_invoice_date_synced = fields.Boolean(
        string="Đã đồng bộ ngày xuất HĐ",
        copy=False,
        default=False,
        help="Đánh dấu đã gửi yêu cầu đồng bộ ngày xuất hóa đơn lên E2. "
             "Chỉ gửi 1 lần khi th_payment_status='paid' va th_vat_invoice_date co gia tri."
    )

    def _th_prepare_reference_invoice(self, invoice_name):
        invoice_name = (invoice_name or "").strip()
        if not invoice_name or invoice_name == "/":
            return False

        return re.sub(r'\W+', '', invoice_name)

    def _th_sync_reference_invoice_from_name(self):
        moves = self.filtered(lambda m: m.move_type == 'out_invoice' and m.name and m.name != '/')
        if not moves:
            return

        update_data = []
        for move in moves:
            new_ref = move._th_prepare_reference_invoice(move.name)
            if new_ref and move.th_reference_invoice != new_ref:
                update_data.append((new_ref, move.id))

        if not update_data:
            return

        query = """
            UPDATE account_move
               SET th_reference_invoice = data.new_ref
              FROM (VALUES %s) AS data(new_ref, id)
             WHERE account_move.id = data.id
        """
        execute_values(
            self.env.cr,
            query,
            update_data,
            template="(%s, %s)"
        )

        self.invalidate_recordset(['th_reference_invoice'])

    @api.model
    def create(self, vals):
        # Gán sổ nhật ký nếu có th_origin_id
        if not vals.get('th_journal_id') and vals.get('th_origin_id'):
            journal = self.env['account.journal'].search([('th_origin_id', '=', vals['th_origin_id'])], limit=1)
            if journal:
                vals['th_journal_id'] = journal.id

        return super().create(vals)

    def write(self, vals):
        res = super(AccountMove, self).write(vals)

        # Đồng bộ mã tham chiếu khi mã hóa đơn thay đổi
        if 'name' in vals and not self.env.context.get('skip_sync_th_reference_invoice'):
            self._th_sync_reference_invoice_from_name()

        # Dong bo thong tin VAT nguoc lai Sale Order
        vat_fields = [
            'th_request_invoice', 'th_vat_type', 'th_buyer_name',
            'th_phone_number', 'th_invoice_email', 'th_vat_payment_method',
            'th_company_name', 'th_vat_number', 'th_budget_unit_code',
            'th_company_address', 'th_citizen_id', 'th_personal_address'
        ]
        
        # Kiem tra xem co truong VAT nao thay doi khong
        sync_vals = {f: vals[f] for f in vat_fields if f in vals}
        
        if sync_vals and not self._context.get('th_sync_vat'):
            for move in self:
                if move.move_type == 'out_invoice' and move.invoice_origin:
                    sale_order = self.env['sale.order'].search([('name', '=', move.invoice_origin)], limit=1)
                    if sale_order:
                        sale_order.with_context(th_sync_vat=True).write(sync_vals)
        return res

    def action_post(self):
        res = super().action_post()
        self._th_sync_reference_invoice_from_name()
        return res

    # Kế thừa nút Đưa về dự thảo của base
    def button_draft(self):
        for record in self:
            if record.env.company.fiscalyear_lock_date and record.date <= record.env.company.fiscalyear_lock_date:
                raise UserError(
                    'Đã khoá kỳ kế toán từ ngày %s , bạn không thể đưa về dự thảo bút toán trước ngày khoá.',
                    record.env.company.fiscalyear_lock_date.strftime("%d/%m/%Y"))
            if (record.th_account_payment_id != None and record.th_account_payment_id.th_state == 'posted') or (
                    record.th_internal_transfer_id != None and record.th_internal_transfer_id.th_state == 'posted'):
                raise UserError(('Bạn không thể đưa về dự thảo bút toán của phiếu: %s') % record.ref)
            if record.th_receipt_expenditure_book_ids.filtered(lambda line: line.th_link_state == True):
                raise UserError('Vui lòng hủy liên kết Sổ thu chi trước khi Đưa về dự thảo!')
        self.line_ids.filtered(lambda
                                   line: line.sale_line_ids.is_downpayment and not line.sale_line_ids.display_type).sale_line_ids._compute_name()
        res = super().button_draft()
        return res

    # Ghi dè hàm của account move để cho phép xóa sổ bút toán trước
    @api.ondelete(at_uninstall=False)
    def _unlink_forbid_parts_of_chain(self):
        return True

    # Logic thay đổi số tiền thừa, ngày thanh toán và trạng thái thanh toán của base (hiện tại không dùng)
    # @api.depends('amount_residual', 'payment_state', 'line_ids.payment_id')
    def _compute_amount_excess_and_final_payment_date(self):
        for move in self:
            if move.move_type not in ('entry', 'out_refund', 'in_refund') and move.amount_total != 0:
                if move.payment_state == 'not_paid':
                    move.th_amount_excess = 0
                    move.th_final_payment_date = False
                    return
                payment_entry = self.search([('ref', 'ilike', move.name),
                                             ('ref', 'not ilike', 'Reversal'),
                                             ('ref', 'not ilike', 'Đảo ngược'),
                                             ('move_type', 'not in', ('out_refund', 'in_refund')),
                                             ('state', '=', 'posted')])

                total_paid = sum(payment_entry.mapped('amount_total'))
                if total_paid > move.amount_total:
                    move.th_amount_excess = total_paid - move.amount_total
                    if move.th_amount_excess > 0 and move.amount_residual == 0:
                        move.payment_state = 'over_payment'
                    elif move.th_amount_excess > 0 and move.amount_residual > 0:
                        move.payment_state = 'partial'
                        move.th_amount_excess = 0
                        if move.amount_residual == move.amount_total:
                            move.payment_state = 'not_paid'
                else:
                    move.th_amount_excess = 0
                    if move.payment_state == 'in_payment':
                        move.update({'payment_state': 'paid'})
                        move.update({'payment_state': 'paid'})

                all_payment_date = payment_entry.mapped('date')
                move.th_final_payment_date = max(all_payment_date) if all_payment_date else None
                if move.payment_state in ('not_paid', 'partial'):
                    move.th_final_payment_date = False

    @api.depends('th_receipt_expenditure_book_ids.th_link_state')
    def _compute_th_receipt_count(self):
        # Tính số lượng phiếu thu chi đã liên kết thực tế (th_link_state = True)
        for move in self:
            move.th_receipt_count = len(move.th_receipt_expenditure_book_ids.filtered(lambda line: line.th_link_state))

    # Logic khi thay đổi Sổ thu chi
    @api.depends('th_receipt_expenditure_book_ids', 'th_receipt_expenditure_book_ids.th_link_state',
                 'th_receipt_expenditure_book_ids.th_amount', 'state', 'th_vat_invoice_date')
    def _compute_th_payment_status(self):
        for move in self:
            # Ngắt logic khi ấn tạo mới phiếu
            if not move.id:
                return
            if move.state == 'posted':
                # Tự động thanh toán với hóa đơn 0 đồng
                if not move.th_receipt_expenditure_book_ids.filtered(
                        lambda line: line.th_link_state == True) and move.amount_total == 0:
                    move.th_payment_status = 'paid'
                    move.th_final_payment_date = date.today()
                    return
                # Logic khi có Sổ thu chi liên kết với hóa đơn
                sale_order_id = self.env['sale.order'].search([('invoice_ids', 'in', move.ids)], limit=1)
                if move.th_receipt_expenditure_book_ids:
                    # Update loại phiếu thu hoặc chi dựa theo loại Hóa đơn vào sổ thu chi đã liên kết
                    if move.move_type in ('out_invoice', 'in_refund', 'out_receipt'):
                        move.th_receipt_expenditure_book_ids.update({'th_payment_type': 'inbound'})
                    elif move.move_type in ('in_invoice', 'out_refund', 'in_receipt'):
                        move.th_receipt_expenditure_book_ids.update({'th_payment_type': 'outbound'})
                    # Update đánh dấu giao dịch nội bộ dựa theo Hóa đơn nội bộ vào sổ thu chi đã liên kết
                    if move.th_internal_move_type:
                        move.th_receipt_expenditure_book_ids.update({'th_is_internal': True})
                    else:
                        move.th_receipt_expenditure_book_ids.update({'th_is_internal': False})
                    # Tính tổng tiền phiếu thu chi đã liên kết và gán giá trị
                    total_linked_amount = sum(move.th_receipt_expenditure_book_ids.filtered(
                        lambda line: line.th_link_state == True).mapped('th_amount'))
                    # Lấy ngày thanh toán phiếu thu chi đã liên kết
                    all_payment_date = move.th_receipt_expenditure_book_ids.filtered(
                        lambda line: line.th_link_state == True).mapped('th_accounting_date')

                    if total_linked_amount == 0:
                        move.th_payment_status = 'not_paid'
                        move.amount_residual = move.amount_total
                    elif total_linked_amount < move.amount_total:
                        move.th_payment_status = 'partial'
                        move.amount_residual = move.amount_total - total_linked_amount
                    elif total_linked_amount > move.amount_total:
                        move.th_payment_status = 'over_payment'
                        move.amount_residual = 0
                    elif total_linked_amount == move.amount_total:
                        move.th_payment_status = 'paid'
                        move.amount_residual = 0

                    if move.th_payment_status in ('not_paid', 'partial'):
                        move.th_amount_excess = 0
                        move.th_final_payment_date = False
                    elif move.th_payment_status in ('paid', 'over_payment'):
                        move.amount_residual = 0
                        move.th_amount_excess = total_linked_amount - move.amount_total
                        move.th_final_payment_date = max(all_payment_date) if all_payment_date else None

                    # [x] Tìm hóa đơn đã thanh toán từ hóa đơn hoàn tiền
                    account_move = move.reversed_entry_id
                    if account_move.exists():
                        # Lấy danh sách các hóa đơn hoàn tiền của hóa đơn thu tiền
                        refund_moves = self.env['account.move'].search([
                            ('reversed_entry_id', '=', account_move.id),
                            ('state', '=', 'posted')
                        ])
                        # Tính tổng tiền các hóa đơn chi đã liên kết với hóa đơn thu
                        total_linked_amount_outbound = sum(
                            refund_moves.mapped(
                                lambda m: sum(
                                    m.th_receipt_expenditure_book_ids
                                    .filtered(lambda l: l.th_link_state)
                                    .mapped('th_amount')
                                )
                            )
                        )
                        # Tính tổng tiền phiếu thu đã liên kết và gán giá trị
                        total_linked_amount_inbound = sum(account_move.th_receipt_expenditure_book_ids.filtered(
                        lambda line: line.th_link_state == True).mapped('th_amount'))
                        # Nếu có hóa đơn hoàn tiền thì cập nhật trạng thái rút của hóa đơn đã thanh toán
                        if total_linked_amount_outbound < total_linked_amount_inbound:
                            account_move.sudo().write({
                                "th_withdraw_status": "partial_withdrawn"
                            })
                        elif total_linked_amount_outbound >= total_linked_amount_inbound:
                            account_move.sudo().write({
                                "th_withdraw_status": "full_withdrawn"
                            })
                else:
                    move.th_payment_status = 'not_paid'
                    move.amount_residual = move.amount_total
                    move.th_amount_excess = 0
                    move.th_final_payment_date = False



    # Button tạo phiếu thu chi trong form Hóa đơn
    def th_action_register_receipt_expenditure(self):
        th_payment_type = False
        if self.move_type in ('out_invoice', 'in_refund', 'out_receipt'):
            th_payment_type = 'inbound'
        elif self.move_type in ('in_invoice', 'out_refund', 'in_receipt'):
            th_payment_type = 'outbound'

        if self.th_internal_move_type:
            th_is_internal = True
        else:
            th_is_internal = False
        return {
            'name': 'Tạo phiếu thu chi',
            'res_model': 'th.receipt.expenditure.book',
            'view_mode': 'form',
            'views': [(self.env.ref('th_finance.th_receipt_expenditure_register_form').id, 'form')],
            'target': 'new',
            'type': 'ir.actions.act_window',
            'context': {
                'default_th_account_move_id': self.id,
                'default_th_reference_invoice': self.th_reference_invoice,
                'default_th_bill_date': date.today(),
                'default_th_amount': self.amount_residual,
                'default_th_payment_type': th_payment_type,
                'default_th_is_internal': th_is_internal,
            },
        }

    # Loại bút toán ra khỏi logic import ID account_move
    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []
        args.append(('move_type', '!=', 'entry'))
        return super(AccountMove, self).name_search(name, args=args, operator=operator, limit=limit)

    # Query update trạng thái thu chi mới từ trạng thái thanh toán của base
    def change_th_payment_status_from_base_payment_state(self):
        self.env.cr.execute("""
                            UPDATE account_move
                            SET th_payment_status = 'not_paid'
                            WHERE payment_state = 'not_paid';
                            UPDATE account_move
                            SET th_payment_status = 'partial'
                            WHERE payment_state = 'partial';
                            UPDATE account_move
                            SET th_payment_status = 'paid'
                            WHERE payment_state = 'paid';
                            UPDATE account_move
                            SET th_payment_status = 'over_payment'
                            WHERE payment_state = 'over_payment';
                            """)

    @api.depends('needed_terms', 'payment_state')
    def _compute_invoice_date_due(self):
        for move in self:
            if move.payment_state in ('paid', 'over_payment'):
                move.invoice_date_due = date.today()

    def th_action_send_mail_invoice(self):
        self.ensure_one()  # Đảm bảo chỉ thao tác trên 1 bản ghi
        # Lấy thông tin kế toán viên đã cấu hình trong thiết lập
        accountants = self.env['res.users'].sudo().search([('id', 'in', eval(
            self.env['ir.config_parameter'].sudo().get_param('th_accountant_receives_email_ids')))])
        # Nếu không có kế toán nhận mail thì ngừng chạy logic
        if not accountants:
            return
        # Lấy email của khách hàng trong hóa đơn
        partner_email = self.partner_id.email or "Không xác định"
        invoice_name = self.name or "Không xác định"
        url_invoice = self.get_base_url() + "/web#id=" + str(self.id) + "&model=" + self._name
        subject = "Yêu cầu xuất hóa đơn"
        body = """
            <div class="container">
                <div class="header">
                  <p>Kính gửi <strong>%s</strong>,</p>
                </div>
                <div class="content">
                  <p>Khách hàng <strong>%s</strong> có yêu cầu xuất hóa đơn cho <strong>%s</strong>.</p>
                  <p><a href="%s" target="_blank" style="display: inline-block; padding: 10px 20px; background-color: #007BFF; color: #fff; text-decoration: none; border-radius: 4px; font-family: Arial, sans-serif;">Xem hóa đơn</a></p>
                </div>
                <div class="footer">
                  <p>Trân trọng,</p>
                  <p>%s.</p>
                </div>
            </div>
        """ % (", ".join(accountants.mapped('name')), self.partner_id.name,
               invoice_name, url_invoice, self.partner_id.name)

        mail_values = {
            'subject': subject,
            'body_html': "<body><div>%s</div></body>" % body,
            'email_from': partner_email,
            'email_to': ", ".join(filter(None, accountants.mapped('email'))) or "Không xác định",
        }

        # Tạo và gửi mail
        mail = self.env['mail.mail'].create(mail_values)
        mail.send()  # Gửi mail
        return True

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
        for move in self:
            if move.th_receipt_expenditure_book_ids:
                move.th_receipt_expenditure_book_ids.th_multiple_link_state_action()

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
        for move in self:
            if move.th_receipt_expenditure_book_ids:
                move.th_receipt_expenditure_book_ids.th_multiple_unlink_state_action()

    # Nút đưa về dự thảo hàng loạt
    def th_multiple_set_to_draft_action(self):
        if th_is_working_hour(self.env.user.tz):
            raise UserError(
                "Chức năng này chỉ được phép thực hiện ngoài giờ hành chính.\n\n"
                "Giờ hành chính:\n"
                "  • Thứ Hai đến Thứ Sáu: 08:00 - 18:00\n"
                "  • Thứ Bảy: 08:00 - 13:00\n\n"
                "Vui lòng thao tác \"ngoài\" khung thời gian trên."
            )
        for move in self:
            if move.state != 'draft':
                if move.th_receipt_expenditure_book_ids.filtered(lambda line: line.th_link_state == True):
                    raise UserError('Vui lòng hủy liên kết Sổ thu chi trước khi Đưa về dự thảo!')
                move.button_draft()

