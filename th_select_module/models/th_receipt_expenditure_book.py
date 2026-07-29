import base64
from io import BytesIO
from zipfile import ZipFile
from uuid import uuid4

from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
from mailmerge import MailMerge
import os


class ThReceiptExpenditureBook(models.Model):
    _inherit = 'th.receipt.expenditure.book'

    th_module = fields.Selection(selection=[('crm', 'CRM'),
                                            ('apm', 'APM'),
                                            ('srm', 'SRM')],
                                 string="Module",
                                 tracking=True)
    th_account_move_line_ids = fields.One2many('th.account.move.line','th_receipt_expenditure_book_id', string='Bút toán phiếu thu')
    th_exported = fields.Boolean(string='Đã xuất báo cáo')
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        # Sinh UUID cho bản ghi mới nếu chưa có
        for vals in vals_list:
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
            # Trường hợp tạo STC không có mã hóa đơn
            if vals.get('th_account_move_id') == False:
                vals['th_module'] = False

        res = super(ThReceiptExpenditureBook, self).create(vals_list)

        for rec in res:
            invoice = rec.th_account_move_id
            if invoice:
                sale_order = self.env['sale.order'].search(
                    [('invoice_ids', 'in', invoice.ids)],
                    limit=1
                )
                if sale_order.th_sale_order == "apm" and sale_order.state == "cancel":
                    raise UserError(_("Đơn hàng đã bị huỷ, không thể ghi nhận thanh toán cho hoá đơn này."))

        return res

    # tìm ma trận hạch toán hóa đơn ko xác định
    def _get_undetermined_matrix(self):
        self.ensure_one()
        return self.env['th.receipt.matrix'].search([
            ('th_undetermined', '=', True),
        ], order='th_priority asc', limit=1)

    def th_sort_products_by_priority(self, products):
        matrix_cache = {}

        def sort_key(r):
            pid = r['product_id'][0]

            # Cache matrix theo product
            if pid not in matrix_cache:
                matrix_cache[pid] = self.env['th.receipt.matrix'].search(
                    [('th_product_id', '=', pid)],
                    order='th_priority asc',
                    limit=1
                )

            # Nếu không có matrix → đẩy xuống cuối
            return matrix_cache[pid].th_priority if matrix_cache[pid] else 9999

        # sorted → không biến đổi list gốc
        return sorted(products, key=sort_key), matrix_cache

    # Lấy số tiền đã hạch toán theo sản phẩm trên hóa đơn
    def _get_allocated_amount_by_product(self):
        self.ensure_one()

        domain = [
            ('th_move_id', '=', self.th_account_move_id.id),
            ('th_receipt_expenditure_book_id', '!=', self.id),
        ]

        data = self.env['th.account.move.line'].read_group(
            domain,
            ['th_product_id', 'th_amount_total:sum'],
            ['th_product_id'],
        )

        return {
            r['th_product_id'][0]: r['th_amount_total']
            for r in data if r['th_product_id']
        }

    # Lấy danh sách sản phẩm trên hóa đơn
    def _get_invoice_product_ids(self):
        self.ensure_one()
        lines = self.env['account.move.line'].search([
            ('move_id', '=', self.th_account_move_id.id),
            ('product_id', '!=', False),
        ])
        return lines.mapped('product_id').ids

    # Lấy ma trận dùng cho tiền dư
    def _get_outstanding_matrix(self):
        self.ensure_one()
        product_ids = self._get_invoice_product_ids()

        # Ưu tiên SP dư
        matrix = self.env['th.receipt.matrix'].search(
            [
                ('th_product_id', 'in', product_ids),
                ('th_outstanding_balance', '=', True),
            ],
            order='th_priority asc',
            limit=1
        )
        if matrix:
            return matrix

        # Fallback: SP priority nhỏ nhất
        return self.env['th.receipt.matrix'].search(
            [('th_product_id', 'in', product_ids)],
            order='th_priority asc',
            limit=1
        )

    # Lấy số tiền còn lại được phép hạch toán trên hóa đơn
    def _get_remaining_invoice_amount(self):
        self.ensure_one()

        invoice_total = sum(
            self.env['account.move.line'].search([
                ('move_id', '=', self.th_account_move_id.id),
                ('product_id', '!=', False),
            ]).mapped('price_subtotal')
        )

        allocated = sum(
            self.env['th.account.move.line'].search([
                ('th_move_id', '=', self.th_account_move_id.id),
            ]).mapped('th_amount_total')
        )

        return invoice_total - allocated

    # Lấy chi tiết sản phẩm để tạo bút toán
    @api.model
    def th_get_product_details(self):
        self.ensure_one()
        rec = self
        res = []

        if not rec.th_account_move_id or rec.th_amount <= 0:
            return res

        # Tổng tiền từng SP trên hóa đơn
        invoice_products = self.env['account.move.line'].read_group(
            [('product_id', '!=', False), ('move_id', '=', rec.th_account_move_id.id)],
            ['product_id', 'price_subtotal'],
            ['product_id'],
        )

        # Sort theo priority ma trận
        invoice_products, matrix_cache = rec.th_sort_products_by_priority(invoice_products)

        # Lấy danh sách đã hạch toán ở các phiếu trước
        allocated_map = rec._get_allocated_amount_by_product()

        remaining = rec.th_amount
        is_out = rec.th_payment_type == 'outbound'

        # Số tiền hóa đơn còn được phép hạch toán
        invoice_remaining = rec._get_remaining_invoice_amount()

        # CHIA THEO SẢN PHẨM HÓA ĐƠN
        for r in invoice_products:
            if remaining <= 0 or invoice_remaining <= 0:
                break

            pid = r['product_id'][0]
            matrix = matrix_cache.get(pid)
            if not matrix:
                continue

            total_invoice_amount = r['price_subtotal'] or 0.0
            allocated_before = allocated_map.get(pid, 0.0)

            # Số tiền SP còn có thể hạch toán
            available = total_invoice_amount - allocated_before
            if available <= 0:
                continue

            amount = min(remaining, available, invoice_remaining)

            remaining -= amount
            invoice_remaining -= amount

            # logic đảo tài khoản theo inbound/outbound
            debit_acc = matrix.th_account_credit_id if is_out else matrix.th_account_debit_id
            credit_acc = matrix.th_account_debit_id if is_out else matrix.th_account_credit_id

            # Tính doanh thu Trường và AUM
            school = amount * matrix.th_percentage_school / 100 if matrix.th_percentage_school else 0.0
            aum = amount - school

            res.append({
                'th_product_id': pid,
                'th_receipt_expenditure_book_id': rec.id,
                'th_move_id': rec.th_account_move_id.id,
                'th_revenue_school': school,
                'th_revenue_aum': aum,
                'th_name': '1',
                'th_account_debit_id': debit_acc.id,
                'th_account_credit_id': credit_acc.id,
                'th_amount_total': amount,
            })

        # XỬ LÝ TIỀN DƯ (SAU KHI CHIA HẾT SP)
        if remaining > 0:
            matrix = rec._get_outstanding_matrix()
            if not matrix:
                raise ValidationError("Không có ma trận để hạch toán tiền dư.")

            # Giữ nguyên logic đảo tài khoản theo inbound/outbound
            debit_acc = matrix.th_account_credit_id if is_out else matrix.th_account_debit_id
            credit_acc = matrix.th_account_debit_id if is_out else matrix.th_account_credit_id

            # Tính doanh thu Trường và AUM
            school = remaining * matrix.th_percentage_school / 100 if matrix.th_percentage_school else 0.0
            aum = remaining - school

            res.append({
                'th_product_id': matrix.th_product_id.id,
                'th_receipt_expenditure_book_id': rec.id,
                'th_move_id': rec.th_account_move_id.id,
                'th_revenue_school': school,
                'th_revenue_aum': aum,
                'th_name': 'Bút toán dư',
                'is_outstanding': True,
                'th_account_debit_id': debit_acc.id,
                'th_account_credit_id': credit_acc.id,
                'th_amount_total': remaining,
            })

        return res

    # tạo bút toán từ phiếu thu
    def th_action_create_entry(self):
        for rec in self:
            if rec.th_account_move_line_ids:
                raise ValidationError(
                    "Phiếu thu đã được tạo bút toán, không thể tạo lại."
                )

            # Có hóa đơn: giữ logic cũ
            if rec.th_account_move_id:
                if rec.th_link_state != True:
                    raise ValidationError(
                        "Phiếu thu chưa liên kết với hóa đơn, không thể tạo bút toán."
                    )

                val_list_product_details = rec.th_get_product_details()

            # Không có hóa đơn: dùng ma trận không xác định
            else:
                val_list_product_details = rec.th_get_undetermined_product_details()

            if val_list_product_details:
                self.env['th.account.move.line'].create(val_list_product_details)

# tạo bút toán cho phiếu thu ko hóa đơn
    def th_get_undetermined_product_details(self):
        self.ensure_one()
        rec = self
        res = []

        if rec.th_amount <= 0:
            return res

        matrix = rec._get_undetermined_matrix()
        if not matrix:
            raise ValidationError(_(
                "Chưa cấu hình ma trận hạch toán cho trường hợp phiếu thu không có hóa đơn. "
                "Vui lòng cấu hình một bản ghi Ma trận hạch toán có đánh dấu 'Không xác định'."
            ))

        is_out = rec.th_payment_type == 'outbound'

        debit_acc = matrix.th_account_credit_id if is_out else matrix.th_account_debit_id
        credit_acc = matrix.th_account_debit_id if is_out else matrix.th_account_credit_id

        school = rec.th_amount * matrix.th_percentage_school / 100 if matrix.th_percentage_school else 0.0
        aum = rec.th_amount - school

        res.append({
            'th_product_id': matrix.th_product_id.id,
            'th_receipt_expenditure_book_id': rec.id,
            'th_move_id': False,
            'th_revenue_school': school,
            'th_revenue_aum': aum,
            'th_name': 'Bút toán không xác định',
            'th_account_debit_id': debit_acc.id,
            'th_account_credit_id': credit_acc.id,
            'th_amount_total': rec.th_amount,
        })

        return res

    # action tạo bút toán hàng loạt
    def th_multiple_create_entry_action(self):
        if not self:
            raise ValidationError(_("Vui lòng chọn ít nhất 1 phiếu thu."))

        error_msgs = []
        success_count = 0

        for rec in self:
            try:
                with self.env.cr.savepoint():
                    rec.th_action_create_entry()
                    success_count += 1
            except Exception as e:
                error_msgs.append(f"{rec.display_name}: {str(e)}")

        message = _("Đã tạo bút toán cho %s phiếu thu.") % success_count
        if error_msgs:
            message += _("\nCác phiếu lỗi:\n- %s") % ("\n- ".join(error_msgs))

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Kết quả tạo bút toán'),
                'message': message,
                'type': 'warning' if error_msgs else 'success',
                'sticky': True,
            }
        }

    # Nút liên kết với hủy liên kết
    def action_change_link_state(self):
        super().action_change_link_state()
        if self.th_account_move_line_ids:
            self.th_account_move_line_ids.unlink()
            self.th_exported = False

    # Nút hủy liên kết hàng loạt
    def th_multiple_unlink_state_action(self):
        super().th_multiple_unlink_state_action()
        if self.th_account_move_line_ids:
            self.th_account_move_line_ids.unlink()
            self.th_exported = False

    # trả cặp tài khoản nợ có
    def th_check_matrix(self, data):
        return self.env['th.receipt.matrix'].search(
            [('th_product_id', '=', int(data['product_id'][0]))],
            order='th_priority asc',
            limit=1
        )

    def th_create_entry(self, val_list_product_detail):
        self.env['account.move.line'].create(val_list_product_detail)

    def write(self, vals):
        # Trường hợp sửa STC không có mã hóa đơn
        if vals.get('th_account_move_id') is False:
            vals['th_module'] = False
        res = super(ThReceiptExpenditureBook, self).write(vals)
        return res

    # Onchange đánh dấu Module
    @api.onchange('th_account_move_id')
    def _onchange_th_module(self):
        for record in self:
            if record.th_account_move_id:
                record.th_module = record.th_account_move_id.th_account_move
            else:
                record.th_module = False

    def _generate_receipt_file(self):
        self.ensure_one()

        module_path = os.path.dirname(os.path.abspath(__file__))
        template_path = os.path.join(
            module_path, "..", "static", "src", "docs", "in_BL_TNUT.docx"
        )
        template_path = os.path.normpath(template_path)

        if not os.path.exists(template_path):
            raise UserError(f"Không tìm thấy template: {template_path}")

        document = MailMerge(template_path)

        merge_data = {
            "F1": self.name or "",
            "F4": "Student Test",
            "F5": "12/09/1999",
            "F6": "Hà Nội",
            "F11": "TCCN",
            "F12": "QTKD",
            "F10": "Test ABC",
            "F21": str(self.th_amount) or "",
            "F22": "Tiền bằng chữ",
            "F9": "Chữ ký",
        }

        document.merge(**merge_data)

        tmp = BytesIO()
        document.write(tmp)
        return tmp.getvalue()

    def generate_receipt(self):
        self.ensure_one()

        return {
            "type": "ir.actions.act_url",
            "url": f"/receipt/export/{self.id}",
            "target": "self",
        }

    # Mở bảng tách sổ thu chi
    def action_open_split_book(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_select_module.action_th_split_receipt_book")
        action['context'] = {'default_th_amount': self.th_amount}
        return action

    def action_generate_receipt_multi(self):
        if not self:
            raise UserError("Không có bản ghi nào được chọn.")

        # --- chỉ 1 bản ghi → xuất trực tiếp DOCX ---
        if len(self) == 1:
            return {
                "type": "ir.actions.act_url",
                "url": f"/receipt/export/{self.id}",
                "target": "self",
            }

        # --- nhiều bản ghi → tạo ZIP ---
        ids_str = ",".join(str(r.id) for r in self)

        return {
            "type": "ir.actions.act_url",
            "url": f"/receipt/export/multi?ids={ids_str}",
            "target": "self",
        }