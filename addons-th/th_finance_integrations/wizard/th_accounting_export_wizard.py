# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import datetime
import io
import xlsxwriter
import base64


class ThAccountingExportWizard(models.TransientModel):
    _name = "th.accounting.export.wizard"
    _description = "Wizard xuất báo cáo dữ liệu hạch toán"

    th_report_template = fields.Selection(
        selection=[
            ("1", "Tổng hợp (giải pháp thu hộ)"),
            ("2", "Ngân hàng (chuyển khoản)"),
            ("3", "Quỹ (tiền mặt)"),
            ("4", "Báo cáo tổng"),
        ],
        string="Mẫu báo cáo",
    )
    data = fields.Binary(string="File", readonly=True)
    filename = fields.Char(
        string="Tên file", readonly=True, default="bao_cao_hach_toan.xlsx"
    )
    selected_receipt_ids = fields.Many2many(
        "th.receipt.expenditure.book",
        string="Phiếu đã chọn",
        readonly=True,
    )
    preview = fields.Html()

    def _format_date(self, date_value):
        """Định dạng ngày với định dạng dd/mm/yyyy."""
        return date_value.strftime('%d/%m/%Y') if date_value else ""

    def _get_preview_data(self):
        self.ensure_one()

        receipts = self.selected_receipt_ids
        lines = receipts.mapped("th_account_move_line_ids")

        tax_configs = self.env["th.tax.configuration"].search([
            ("th_origin_id", "in", receipts.mapped("th_account_journal_id.th_origin_id").ids)
        ])
        tax_map = {x.th_origin_id.id: x.th_tax or "" for x in tax_configs}

        datas = []
        for rec in lines:
            receipt = rec.th_receipt_expenditure_book_id
            inv = receipt.th_account_move_id
            partner = inv.partner_id
            birthday = self._format_date(partner.th_birthday)
            partner_name = partner.name or ""
            product_symbol = rec.th_product_id.th_product_symbol or ""
            school_tax_code = tax_map.get(receipt.th_account_journal_id.th_origin_id.id, "")
            program = receipt.th_account_journal_id.th_origin_id.th_code or ""

            hp_text = f"HP {partner_name} {birthday}".strip()
            lhp_text = f"LHP {partner_name} {birthday}".strip()
            product_text = f"{product_symbol} {partner_name} {birthday}".strip()

            row = {
                "accounting_date": self._format_date(receipt.th_accounting_date),
                "document_date": self._format_date(receipt.th_bill_date),
                "debit": rec.th_account_debit_id.code or "",
                "credit": rec.th_account_credit_id.code or "",
                "amount": rec.th_amount_total or 0,
                "program": program,
            }

            if self.th_report_template == "1":
                row.update({
                    "col_1": hp_text,
                    "col_2": product_text,
                    "col_3": "",
                    "col_4": school_tax_code,
                })
            elif self.th_report_template == "2":
                row.update({
                    "col_1": school_tax_code,
                    "col_2": "",
                    "col_3": "",
                    "col_4": lhp_text,
                    "col_5": product_text,
                })
            elif self.th_report_template == "3":
                row.update({
                    "col_1": school_tax_code,
                    "col_2": lhp_text,
                    "col_3": product_text,
                })
            elif self.th_report_template == "4":
                row.update({
                    "col_1": school_tax_code,  # Mã đối tượng
                    "col_2": "",  # Nộp vào TK
                    "col_3": "",  # Mở tại NH
                    "col_4": lhp_text,  # Diễn giải lý do thu
                    "col_5": lhp_text,  # Diễn giải lý do nộp
                    "col_6": hp_text,  # Diễn giải
                    "col_7": product_text,  # Diễn giải (hạch toán)
                    "col_8": "",  # Đối tượng nợ
                    "col_9": school_tax_code,  # Đối tượng có
                })

            datas.append(row)

        return datas

    def action_preview(self):
        """Xem trước báo cáo hạch toán."""
        self.ensure_one()

        ir_ui_view = self.env["ir.ui.view"]
        datas = self._get_preview_data()
        template_label = dict(self._fields["th_report_template"].selection).get(
            self.th_report_template, ""
        )

        self.preview = ir_ui_view._render_template(
            "th_finance_integrations.th_preview_accounting_report",
            {
                "datas": datas,
                "th_report_template": template_label,
            },
        )

        return {
            "type": "ir.actions.act_window",
            "name": "Xem trước báo cáo hạch toán",
            "res_model": "th.accounting.export.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "new",
            "context": dict(self.env.context),
        }

    def action_export(self):
        """Xuất báo cáo ra file Excel"""

        # Kiểm tra xuất báo cáo quỹ
        if self.th_report_template == "3":
            return self.export_fund_report()
        # Kiểm tra xuất báo cáo ngân hàng
        elif self.th_report_template == "2":
            return self.export_bank_transfer_report()
        # Kiểm tra xuất báo cáo tổng hợp
        elif self.th_report_template == "1":
            return self.export_sumary_report()
        elif self.th_report_template == "4":
            return self.export_extended_report()
        else:
            raise UserError("Vui lòng chọn mẫu để xuất báo cáo!")

    # Hàm xuất báo cáo tổng hợp
    def export_sumary_report(self):
        # Chuẩn bị workbook
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {"in_memory": True})
        ws = workbook.add_worksheet("BaoCao")

        # Styles
        fmt_header = workbook.add_format(
            {
                "bold": True,
                "align": "center",
                "valign": "vcenter",
                "border": 1,
                "font_size": 12,
                "bg_color": "#FBF2CE",
            }
        )
        fmt_text = workbook.add_format({"border": 1})
        fmt_num = workbook.add_format({"border": 1, "num_format": "#,##0.00"})
        fmt_date = workbook.add_format({"border": 1, "num_format": "dd/mm/yyyy"})

        headers = [
            "Ngày hạch toán",
            "Ngày chứng từ",
            "Diễn giải",
            "Diễn giải (hạch toán)",
            "Đối tượng nợ",
            "Đối tượng có",
            "TK Nợ",
            "TK Có",
            "Số tiền",
            "Công trình"
        ]
        ws.freeze_panes(1, 0)
        for c, h in enumerate(headers):
            ws.write(0, c, h, fmt_header)

        ids = self.env.context.get("active_ids") or []
        receipts = self.env["th.receipt.expenditure.book"].browse(ids)
        lines = receipts.th_account_move_line_ids

        # Ghi dữ liệu vào file Excel
        row = 1
        for rec in lines:
            receipt = rec.th_receipt_expenditure_book_id
            inv = rec.th_receipt_expenditure_book_id.th_account_move_id

            # Ngày hạch toán
            accounting_date = self._format_date(receipt.th_accounting_date)
            # Ngày chứng từ
            document_date = self._format_date(receipt.th_bill_date)

            # Diễn giải
            th_birthday = inv.partner_id.th_birthday
            th_birthday_format = self._format_date(th_birthday)
            th_partner_name = inv.partner_id.name or ""
            explain = f"HP {th_partner_name} {th_birthday_format}".strip()

            # Diễn giải (hạch toán)
            th_product_symbol = rec.th_product_id.th_product_symbol or ""
            explain_accounting = f"{th_product_symbol} {th_partner_name} {th_birthday_format}".strip()

            # Đối tượng nợ
            ecom_tax = ""

            # Đối tượng có
            tax_config = self.env["th.tax.configuration"].search(
                [("th_origin_id", "=", receipt.th_account_journal_id.th_origin_id.id)], limit=1
            )
            school_tax_code = tax_config.th_tax or ""

            # TK Nợ
            th_debit = rec.th_account_debit_id.code or ""
            # TK Có
            th_credit = rec.th_account_credit_id.code or ""
            th_amount_total = rec.th_amount_total or 0
            # Công trình
            abbreviations_programs = receipt.th_account_journal_id.th_origin_id.th_code or ""

            # Tạo giá trị cho từng cột trong báo cáo
            values = [
                accounting_date,
                document_date,
                explain,
                explain_accounting,
                ecom_tax,
                school_tax_code,
                th_debit,
                th_credit,
                th_amount_total,
                abbreviations_programs
            ]

            # Ghi dữ liệu vào worksheet
            for col, val in enumerate(values):
                if isinstance(val, (int, float)):
                    ws.write(row, col, val, fmt_num)
                else:
                    ws.write(row, col, val or "", fmt_text)
            row += 1

        # Tự động điều chỉnh chiều rộng cột
        for c in range(len(headers)):
            ws.set_column(c, c, 16)

        workbook.close()
        buffer.seek(0)
        data = buffer.read()

        # Tạo attachment để tải về
        filename = "Báo cáo tổng hợp (Giải pháp thu hộ) %s.xlsx" % fields.Date.today()
        attachment = self.env["ir.attachment"].create(
            {
                "name": filename,
                "datas": base64.b64encode(data),
                "res_model": "th.accounting.export.wizard",
                "res_id": self.id,
                "type": "binary",
                "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            }
        )
        receipts.write({'th_exported': True})
        url = "/web/content/%s?download=1" % attachment.id
        return {
            "type": "ir.actions.act_url",
            "url": url,
            "target": "self",
        }

    # Hàm xuất báo cáo quỹ
    def export_fund_report(self):
        # Chuẩn bị workbook
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {"in_memory": True})
        ws = workbook.add_worksheet("BaoCao")

        # Styles
        fmt_header = workbook.add_format(
            {
                "bold": True,
                "align": "center",
                "valign": "vcenter",
                "border": 1,
                "font_size": 12,
                "bg_color": "#FBF2CE",
            }
        )
        fmt_text = workbook.add_format({"border": 1})
        fmt_num = workbook.add_format({"border": 1, "num_format": "#,##0.00"})
        fmt_date = workbook.add_format({"border": 1, "num_format": "dd/mm/yyyy"})

        headers = [
            "Ngày hạch toán",
            "Ngày chứng từ",
            "Mã đối tượng",
            "Diễn giải lý do nộp",
            "Diễn giải (hạch toán)",
            "TK Nợ",
            "TK Có",
            "Số tiền",
            "Công trình"
        ]
        ws.freeze_panes(1, 0)
        for c, h in enumerate(headers):
            ws.write(0, c, h, fmt_header)

        ids = self.env.context.get("active_ids") or []
        receipts = self.env["th.receipt.expenditure.book"].browse(ids)
        lines = receipts.th_account_move_line_ids

        # Ghi dữ liệu vào file Excel
        row = 1
        for rec in lines:
            receipt = rec.th_receipt_expenditure_book_id
            inv = rec.th_receipt_expenditure_book_id.th_account_move_id

            # Ngày hạch toán
            accounting_date = self._format_date(receipt.th_accounting_date)
            # Ngày chứng từ
            document_date = self._format_date(receipt.th_bill_date)
            # Mã đối tượng
            tax_config = self.env["th.tax.configuration"].search(
                [("th_origin_id", "=", receipt.th_account_journal_id.th_origin_id.id)], limit=1
            )
            school_tax_code = tax_config.th_tax or ""
            # Diễn giải lý do nộp
            th_birthday = inv.partner_id.th_birthday
            th_birthday_format = self._format_date(th_birthday)
            th_partner_name = inv.partner_id.name or ""
            explain_reason = f"LHP {th_partner_name} {th_birthday_format}".strip()
            # Diễn giải (hạch toán)
            th_product_symbol = rec.th_product_id.th_product_symbol or ""
            explain_accounting = f"{th_product_symbol} {th_partner_name} {th_birthday_format}".strip()
            # TK Nợ
            th_debit = rec.th_account_debit_id.code or ""
            # TK Có
            th_credit = rec.th_account_credit_id.code or ""
            th_amount_total = rec.th_amount_total or 0
            # Công trình
            abbreviations_programs = receipt.th_account_journal_id.th_origin_id.th_code or ""

            # Tạo giá trị cho từng cột trong báo cáo
            values = [
                accounting_date,
                document_date,
                school_tax_code,
                explain_reason,
                explain_accounting,
                th_debit,
                th_credit,
                th_amount_total,
                abbreviations_programs
            ]

            # Ghi dữ liệu vào worksheet
            for col, val in enumerate(values):
                if isinstance(val, (int, float)):
                    ws.write(row, col, val, fmt_num)
                else:
                    ws.write(row, col, val or "", fmt_text)
            row += 1

        # Tự động điều chỉnh chiều rộng cột
        for c in range(len(headers)):
            ws.set_column(c, c, 16)

        workbook.close()
        buffer.seek(0)
        data = buffer.read()

        # Tạo attachment để tải về
        filename = "bao_cao_quy_tien_mat_%s.xlsx" % fields.Date.today()
        attachment = self.env["ir.attachment"].create(
            {
                "name": filename,
                "datas": base64.b64encode(data),
                "res_model": "th.accounting.export.wizard",
                "res_id": self.id,
                "type": "binary",
                "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            }
        )
        receipts.write({'th_exported': True})
        url = "/web/content/%s?download=1" % attachment.id
        return {
            "type": "ir.actions.act_url",
            "url": url,
            "target": "self",
        }

    # Hàm xuất báo cáo ngân hàng
    def export_bank_transfer_report(self):
        # Chuẩn bị workbook
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {"in_memory": True})
        ws = workbook.add_worksheet("BaoCao")

        # Styles
        fmt_header = workbook.add_format(
            {
                "bold": True,
                "align": "center",
                "valign": "vcenter",
                "border": 1,
                "font_size": 12,
                "bg_color": "#FBF2CE",
            }
        )
        fmt_text = workbook.add_format({"border": 1})
        fmt_num = workbook.add_format({"border": 1, "num_format": "#,##0.00"})
        fmt_date = workbook.add_format({"border": 1, "num_format": "dd/mm/yyyy"})

        headers = [
            "Ngày hạch toán",
            "Ngày chứng từ",
            "Mã đối tượng",
            "Nộp vào TK",
            "Mở tại NH",
            "Diễn giải lý do thu",
            "Diễn giải (hạch toán)",
            "TK Nợ",
            "TK Có",
            "Số tiền",
            "Công trình"
        ]
        ws.freeze_panes(1, 0)
        for c, h in enumerate(headers):
            ws.write(0, c, h, fmt_header)

        ids = self.env.context.get("active_ids") or []
        receipts = self.env["th.receipt.expenditure.book"].browse(ids)
        lines = receipts.th_account_move_line_ids

        # Ghi dữ liệu vào file Excel
        row = 1
        for rec in lines:
            receipt = rec.th_receipt_expenditure_book_id
            inv = rec.th_receipt_expenditure_book_id.th_account_move_id

            # Ngày hạch toán
            accounting_date = self._format_date(receipt.th_accounting_date)
            # Ngày chứng từ
            document_date = self._format_date(receipt.th_bill_date)
            # Mã đối tượng
            tax_config = self.env["th.tax.configuration"].search(
                [("th_origin_id", "=", receipt.th_account_journal_id.th_origin_id.id)], limit=1
            )
            school_tax_code = tax_config.th_tax or ""
            # Nộp vào TK (để "")
            deposit_to_account = ""
            # Mở tại NH (để "")
            open_at_bank = ""
            # Diễn giải lý do thu
            th_birthday = inv.partner_id.th_birthday
            th_birthday_format = self._format_date(th_birthday)
            th_partner_name = inv.partner_id.name or ""
            explain_reason = f"LHP {th_partner_name} {th_birthday_format}".strip()
            # Diễn giải (hạch toán)
            th_product_symbol = rec.th_product_id.th_product_symbol or ""
            explain_accounting = f"{th_product_symbol} {th_partner_name} {th_birthday_format}".strip()
            # TK Nợ
            th_debit = rec.th_account_debit_id.code or ""
            # TK Có
            th_credit = rec.th_account_credit_id.code or ""
            th_amount_total = rec.th_amount_total or 0
            # Công trình
            abbreviations_programs = receipt.th_account_journal_id.th_origin_id.th_code or ""

            # Tạo giá trị cho từng cột trong báo cáo
            values = [
                accounting_date,
                document_date,
                school_tax_code,
                deposit_to_account,
                open_at_bank,
                explain_reason,
                explain_accounting,
                th_debit,
                th_credit,
                th_amount_total,
                abbreviations_programs
            ]

            # Ghi dữ liệu vào worksheet
            for col, val in enumerate(values):
                if isinstance(val, (int, float)):
                    ws.write(row, col, val, fmt_num)
                else:
                    ws.write(row, col, val or "", fmt_text)
            row += 1

        # Tự động điều chỉnh chiều rộng cột
        for c in range(len(headers)):
            ws.set_column(c, c, 16)

        workbook.close()
        buffer.seek(0)
        data = buffer.read()

        # Tạo attachment để tải về
        filename = "bao_cao_ngan_hang_chuyen_khoan_%s.xlsx" % fields.Date.today()
        attachment = self.env["ir.attachment"].create(
            {
                "name": filename,
                "datas": base64.b64encode(data),
                "res_model": "th.accounting.export.wizard",
                "res_id": self.id,
                "type": "binary",
                "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            }
        )
        receipts.write({'th_exported': True})
        url = "/web/content/%s?download=1" % attachment.id
        return {
            "type": "ir.actions.act_url",
            "url": url,
            "target": "self",
        }

    def export_extended_report(self):
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {"in_memory": True})
        ws = workbook.add_worksheet("BaoCao")

        fmt_header = workbook.add_format(
            {
                "bold": True,
                "align": "center",
                "valign": "vcenter",
                "border": 1,
                "font_size": 12,
                "bg_color": "#FBF2CE",
            }
        )
        fmt_text = workbook.add_format({"border": 1})
        fmt_num = workbook.add_format({"border": 1, "num_format": "#,##0.00"})

        headers = [
            "Ngày hạch toán",
            "Ngày chứng từ",
            "Mã đối tượng",
            "Nộp vào TK",
            "Mở tại NH",
            "Diễn giải lý do thu",
            "Diễn giải lý do nộp",
            "Diễn giải",
            "Diễn giải (hạch toán)",
            "Đối tượng nợ",
            "Đối tượng có",
            "TK Nợ",
            "TK Có",
            "Số tiền",
            "Công trình",
        ]

        ws.freeze_panes(1, 0)
        for c, h in enumerate(headers):
            ws.write(0, c, h, fmt_header)

        ids = self.env.context.get("active_ids") or []
        receipts = self.env["th.receipt.expenditure.book"].browse(ids)
        lines = receipts.th_account_move_line_ids

        row = 1
        for rec in lines:
            receipt = rec.th_receipt_expenditure_book_id
            inv = receipt.th_account_move_id

            accounting_date = self._format_date(receipt.th_accounting_date)
            document_date = self._format_date(receipt.th_bill_date)

            tax_config = self.env["th.tax.configuration"].search(
                [("th_origin_id", "=", receipt.th_account_journal_id.th_origin_id.id)],
                limit=1
            )
            school_tax_code = tax_config.th_tax or ""

            deposit_to_account = ""
            open_at_bank = ""

            th_birthday = inv.partner_id.th_birthday
            th_birthday_format = self._format_date(th_birthday)
            th_partner_name = inv.partner_id.name or ""

            explain_reason_collect = f"LHP {th_partner_name} {th_birthday_format}".strip()
            explain_reason_pay = f"LHP {th_partner_name} {th_birthday_format}".strip()
            explain = f"HP {th_partner_name} {th_birthday_format}".strip()

            th_product_symbol = rec.th_product_id.th_product_symbol or ""
            explain_accounting = f"{th_product_symbol} {th_partner_name} {th_birthday_format}".strip()

            object_debit = ""
            object_credit = school_tax_code

            th_debit = rec.th_account_debit_id.code or ""
            th_credit = rec.th_account_credit_id.code or ""
            th_amount_total = rec.th_amount_total or 0
            abbreviations_programs = receipt.th_account_journal_id.th_origin_id.th_code or ""

            values = [
                accounting_date,
                document_date,
                school_tax_code,
                deposit_to_account,
                open_at_bank,
                explain_reason_collect,
                explain_reason_pay,
                explain,
                explain_accounting,
                object_debit,
                object_credit,
                th_debit,
                th_credit,
                th_amount_total,
                abbreviations_programs,
            ]

            for col, val in enumerate(values):
                if isinstance(val, (int, float)):
                    ws.write(row, col, val, fmt_num)
                else:
                    ws.write(row, col, val or "", fmt_text)
            row += 1

        for c in range(len(headers)):
            ws.set_column(c, c, 16)

        workbook.close()
        buffer.seek(0)
        data = buffer.read()

        filename = "bao_cao_hach_toan_mau_mo_rong_%s.xlsx" % fields.Date.today()
        attachment = self.env["ir.attachment"].create(
            {
                "name": filename,
                "datas": base64.b64encode(data),
                "res_model": "th.accounting.export.wizard",
                "res_id": self.id,
                "type": "binary",
                "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            }
        )
        receipts.write({'th_exported': True})
        url = "/web/content/%s?download=1" % attachment.id
        return {
            "type": "ir.actions.act_url",
            "url": url,
            "target": "self",
        }


# import base64 đặt cuối để tránh cảnh báo import unused khi chạy kiểm thử
import base64