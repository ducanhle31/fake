from odoo import fields, models, api, _
from odoo.exceptions import UserError
from datetime import date, datetime, time
from pytz import timezone


class ThReceiptExpenditureBook(models.Model):
    _inherit = 'th.receipt.expenditure.book'

    th_content_statement = fields.Char(string="Nội dung sao kê", tracking=True)
    th_module_id = fields.Many2one('therp.module', string="Module")
    th_receipt_location = fields.Selection(related='th_account_journal_id.th_receipt_location', store=True)
    th_pay_method = fields.Selection(related='th_account_journal_id.th_pay_method', store=True)
    th_is_accounting = fields.Boolean(compute="_compute_is_accounting", string="Đã sinh bút toán", store=True, default=False)
    th_statement_id = fields.Many2one('th.account.statement', string="Trạng thái sao kê", tracking=True)
    th_exported = fields.Boolean(string='Đã xuất báo cáo')

    def action_export_excel(self):
        if not self:
            raise UserError(_("Không có bản ghi nào để xuất."))

        wizard = self.env['th.receipt.expenditure.export.wizard'].create({})
        wizard = wizard.with_context(active_ids=self.ids)
        return wizard.action_export()

    # Hàm mở popup xuất báo cáo hạch toán
    def action_open_popup_accounting_report(self):
        return {
            "type":"ir.actions.act_window",
            "name":"Xuất báo cáo hạch toán",
            "res_model":"th.accounting.export.wizard",
            "view_mode":"form",
            "target":"new",
            "context": {
                "active_ids": self.ids,
                "default_selected_receipt_ids": [(6, 0, self.ids)],
            }
        }

    @api.depends("th_account_move_line_ids")
    def _compute_is_accounting(self):
        for rec in self:
            if rec.th_account_move_line_ids:
                rec.th_is_accounting = True
            else:
                rec.th_is_accounting = False

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        for rec in records:
            statement = rec.th_statement_id
            if statement:
                statement.write({
                    'state': 'receipt_created',
                    'th_receipt_expenditure_book_id': rec.id
                })

                # GHI LOGNOTE TẠO PHIẾU THU HÓA ĐƠN TRÊN SAO KÊ
                statement.message_post(
                    body=_(f"✅ Tạo phiếu thu trên sao kê thành công."),
                    message_type='comment',
                    subtype_xmlid='mail.mt_note'
                )

        return records

    # Mở rộng hàm unlink, khi xóa phiếu thu có sao kê tự động chuyển trạng thái sao kê về nháp
    def unlink(self):
        statements = self.mapped("th_statement_id")
        res = super().unlink()
        statements.write({"state": "draft"})
        return res

    # Cập nhật diễn giải
    def update_th_description(self):
        for rec in self:
            invoice = rec.th_account_move_id
            if not invoice:
                raise UserError(_("Phiếu thu chưa liên kết với hóa đơn nào."))

            th_partner_id = invoice.partner_id.name if invoice.partner_id else "NoPartner"
            th_invoice_birthday = (
                invoice.th_invoice_birthday.strftime("%d/%m/%Y")
                if invoice.th_invoice_birthday else "NoBirthday"
            )
            base = f"LHP.{th_partner_id}.{th_invoice_birthday}"

            if rec.th_module == 'srm':
                th_student_code = invoice.th_student_code if invoice.th_student_code else "NoStudentCode"
                rec.th_description = f"{base}.{th_student_code}"
            elif rec.th_module == 'crm':
                th_station_id = invoice.th_admissions_station_id.name if invoice.th_admissions_station_id else "NoStation"
                rec.th_description = f"{th_station_id}.{base}"
            else:
                rec.th_description = base
