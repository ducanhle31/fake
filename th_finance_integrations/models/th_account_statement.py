from odoo import models, fields, api
from odoo.exceptions import UserError


class ThAccountStatement(models.Model):
    _inherit = "th.account.statement"

    th_module_id = fields.Selection(selection=[('crm', 'CRM'), ('apm', 'APM'), ('srm', 'SRM')],string="Module", default= False, tracking=True)
    th_receipt_expenditure_book_id = fields.Many2one('th.receipt.expenditure.book', string='Sổ thu chi', tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        """Xử lý tự động khi tạo mới hoặc import"""
        records = super().create(vals_list)

        # Liên kết hóa đơn sau khi tạo
        for rec in records:
            rec._link_invoice()
        return records

    def write(self, vals):
        """Cập nhật liên kết khi thay đổi mã tham chiếu"""
        res = super().write(vals)
        for rec in self:
            # Auto link khi đổi mã tham chiếu / nội dung
            if 'th_reference_invoice' in vals or 'th_description' in vals:
                rec._link_invoice()
                continue

            # TS/VH gán thủ công hóa đơn
            if 'th_account_invoice_ids' in vals:
                invoices = rec.th_account_invoice_ids

                unpaid = invoices.filtered(
                    lambda i: i.payment_state in ('not_paid', 'partial')
                )
                paid = invoices.filtered(
                    lambda i: i.payment_state in ('paid', 'over_payment')
                )

                if len(unpaid) == 1 and len(paid) < 1:
                    rec.update({
                        'th_state_link_invoice': 'success',
                        'th_link_status': False,
                        'state': 'confirmed',
                        'th_module_id': unpaid.th_account_move,
                    })
                elif len(unpaid) < 1 and len(paid) == 1:
                    rec.update({
                        'th_state_link_invoice': 'failed',
                        'th_link_status': 'paid_invoice_before',
                        'state': 'draft',
                        'th_module_id': paid.th_account_move,
                    })
                elif len(unpaid) + len(paid) > 1:
                    rec.update({
                        'th_state_link_invoice': 'failed',
                        'th_link_status': 'paid_multiple_invoices',
                        'state': 'draft',
                        'th_module_id': invoices[0].th_account_move if invoices else False,
                    })
                else:
                    rec.update({
                        'th_state_link_invoice': 'failed',
                        'th_link_status': 'missing_reference',
                        'state': 'draft',
                        'th_module_id': False,
                    })

            if 'th_state_link_invoice' in vals:
                if vals['th_state_link_invoice'] == 'success':
                    rec.state = 'confirmed'
                else:
                    rec.state = 'draft'
        return res

    def _link_invoice(self):
        """Tìm & liên kết hóa đơn"""
        self.ensure_one()
        # Lưu trạng thái cũ để xác định undefined / failed
        old_state = self.th_state_link_invoice

        self.update({
            'th_account_invoice_ids': [(5, 0, 0)],
            'th_state_link_invoice': False,
            'th_link_status': False,
        })

        if not self.th_reference_invoice:
            self.th_state_link_invoice = (
                "failed" if old_state != "undefined" else "undefined"
            )
            if old_state != "undefined":
                self.th_link_status = "missing_reference"
            return

        # Tìm hóa đơn theo mã tham chiếu
        invoice = self.env['account.move'].search([
            ('move_type', '=', 'out_invoice'),
            ('th_reference_invoice', '=', self.th_reference_invoice)
        ], limit=1)

        if not invoice:
            self.th_state_link_invoice = (
                "failed" if old_state != "undefined" else "undefined"
            )
            if old_state != "undefined":
                self.th_link_status = "missing_reference"
            return

        # Tự động gán module nếu tìm thấy mã tham chiếu hóa đơn
        self.th_module_id = invoice.th_account_move

        invoices_to_link = invoice

        crm = invoice.th_crm_lead_name and self.env['crm.lead'].search([
            ('name_id_sequence', '=', invoice.th_crm_lead_name
        )],limit=1)

        if crm:
            # Tìm các hóa đơn chưa thanh toán khác của cùng cơ hội
            other_invoices = self.env['account.move'].search([
                ('id', '!=', invoice.id),
                ('th_crm_lead_name', '=', crm.name_id_sequence),
                ('move_type', '=', 'out_invoice'),
                ('state', '=', 'posted'),
                ('th_payment_status', 'in', ('not_paid', 'partial')),
            ])

            if other_invoices:
                invoices_to_link |= other_invoices

        # Thêm hóa đơn tìm được vào sao kê
        self.th_account_invoice_ids = [(6, 0, invoices_to_link.ids)]

    # Button tạo phiếu thu chi trong form Sao kê
    def th_action_register_receipt_expenditure_statement(self):
        self.ensure_one()
        invoices = self.th_account_invoice_ids

        # if not invoices:
        #     raise UserError("Không có hóa đơn để tạo phiếu thu chi.")

        context = {
            'allowed_move_ids': invoices.ids,
            'default_th_reference_invoice': self.th_reference_invoice,
            'default_th_accounting_date': self.th_payment_date,
            'default_th_bill_date': self.th_payment_date,
            'default_th_amount': self.th_amount,
            'default_th_account_journal_id': self.th_account_journal_id.id,
            'default_th_module': self.th_module_id,
            'default_th_description': self._build_receipt_description(invoices[0]) if invoices else self.th_description,
            'default_th_content_statement': self.th_description,
            'default_th_statement_id': self.id,
            'default_th_payment_type': 'inbound'
        }

        if len(invoices) == 1:
            context['default_th_account_move_id'] = invoices.id

        return {
            'name': 'Tạo phiếu thu chi',
            'type': 'ir.actions.act_window',
            'res_model': 'th.receipt.expenditure.book',
            'view_mode': 'form',
            'views': [(self.env.ref(
                'th_finance_integrations.th_receipt_expenditure_register_statement_form'
            ).id, 'form')],
            'target': 'new',
            'context': context,
        }

    # Tạo diễn giải phiếu thu từ hóa đơn
    def _build_receipt_description(self, invoice):
        th_partner_id = invoice.partner_id.name if invoice.partner_id else "NoPartner"
        th_invoice_birthday = (
            invoice.th_invoice_birthday.strftime("%d/%m/%Y")
            if invoice.th_invoice_birthday else "NoBirthday"
        )
        base = f"LHP.{th_partner_id}.{th_invoice_birthday}"

        if self.th_module_id == 'srm':
            th_student_code = invoice.th_student_code if invoice.th_student_code else "NoStudentCode"
            return f"{base}.{th_student_code}"
        elif self.th_module_id == 'crm':
            th_station_id = invoice.th_admissions_station_id.name if invoice.th_admissions_station_id else "NoStation"
            return f"{th_station_id}.{base}"

        return base

    # Tạo phiếu thu hàng loạt từ danh sách sao kê
    def action_create_receipt_multi(self):
        statements = self


        Receipt = self.env['th.receipt.expenditure.book']
        receipts_vals = []

        for st in statements:
            # Nếu đã tạo phiếu thu thì bỏ qua
            if st.state == "receipt_created":
                continue

            invoices = st.th_account_invoice_ids

            receipts_vals.append({
                'th_account_move_id': invoices[0].id if invoices else False,
                'th_statement_id': st.id,
                'th_accounting_date': st.th_payment_date,
                'th_bill_date': st.th_payment_date,
                'th_account_journal_id': st.th_account_journal_id.id,
                'th_amount': st.th_amount,
                'th_module': st.th_module_id,
                'th_description': st._build_receipt_description(invoices[0]) if invoices else st.th_description,
                'th_content_statement': st.th_description,
                'th_payment_type': 'inbound'
            })

        if not receipts_vals:
            raise UserError("Không có phiếu thu nào được tạo.")

        Receipt.create(receipts_vals)

        statements.write({'state': 'receipt_created'})

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công',
                'message': f'Đã tạo thành công {len(receipts_vals)} phiếu thu.',
                'type': 'success',
                'sticky': False,
            }
        }

    # Hàm mở form wizard chia module cho danh sách sao kê
    def action_open_account_statement_split(self):

        return {
            "type":"ir.actions.act_window",
            "name":"Chia cơ hội cho danh sách sao kê",
            "res_model":"th.account.statement.split",
            "view_mode":"form",
            "target":"new",
        }
