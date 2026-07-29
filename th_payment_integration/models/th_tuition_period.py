from odoo import fields, models, api, _
from typing import Any
from typing_extensions import Self
import io
import base64
import xlsxwriter
from PIL import Image


class TuitionPeriod(models.Model):
    _inherit = 'th.tuition.period'

    def _resize_qr_image(self, image_bytes, size=200):
        image = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
        image.thumbnail((size, size), Image.LANCZOS)
        canvas = Image.new("RGBA", (size, size), "WHITE")
        x = (size - image.width) // 2
        y = (size - image.height) // 2
        canvas.paste(image, (x, y), image)
        output = io.BytesIO()
        canvas.convert("RGB").save(output, format="PNG")
        output.seek(0)
        return output

    def action_export_students_excel(self):
        self.ensure_one()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Danh sách sinh viên')

        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
        })

        text_format = workbook.add_format({
            'border': 1,
            'valign': 'vcenter',
            'align': 'center',
        })

        name_format = workbook.add_format({
            'border': 1,
            'valign': 'vcenter',
            'text_wrap': True,
        })

        qr_format = workbook.add_format({
            'border': 1,
            'valign': 'vcenter',
            'align': 'center',
        })

        headers = [
            'STT',
            'Mã khách hàng',
            'Sinh viên',
            'Trường',
            'Ngành',
            'Khóa',
            'Lớp chuyên ngành',
            'Mã sinh viên (Trường)',
            'Trạng thái',
            'Mã QR thanh toán',
        ]

        for col, header in enumerate(headers):
            sheet.write(0, col, header, header_format)

        sheet.set_column(0, 0, 8)
        sheet.set_column(1, 1, 20)
        sheet.set_column(2, 2, 35)
        sheet.set_column(3, 3, 30)
        sheet.set_column(4, 4, 30)
        sheet.set_column(5, 5, 20)
        sheet.set_column(6, 6, 25)
        sheet.set_column(7, 7, 25)
        sheet.set_column(8, 8, 20)
        sheet.set_column(9, 9, 30)

        row = 1
        tickets = self.th_tuition_ticket_ids

        for index, rec in enumerate[Self](tickets, start=1):
            sheet.set_row(row, 160)

            sheet.write(row, 0, index, text_format)
            sheet.write(row, 1, rec.th_code or '', text_format)
            sheet.write(row, 2, rec.th_partner_id.th_student_name if rec.th_partner_id else '', name_format)
            sheet.write(row, 3, rec.th_origin_id.name if rec.th_origin_id else '', text_format)
            sheet.write(row, 4, rec.th_major_id.name if rec.th_major_id else '', text_format)
            sheet.write(row, 5, rec.th_class or '', text_format)
            sheet.write(row, 6, rec.th_specialization_class or '', text_format)
            sheet.write(row, 7, rec.th_student_code or '', text_format)
            sheet.write(
                row,
                8,
                dict[Any, Any](rec._fields['state']._description_selection(self.env)).get(rec.state, rec.state or ''),
                text_format
            )

            sheet.write_blank(row, 9, None, qr_format)

            qr_data = rec.th_qr_code

            if qr_data:
                try:
                    if isinstance(qr_data, str):
                        qr_data = qr_data.encode()
                    image_bytes = base64.b64decode(qr_data)
                    image_stream = self._resize_qr_image(image_bytes, size=200)
                    sheet.insert_image(row, 9, 'qr.png', {
                        'image_data': image_stream,
                        'x_offset': 10,
                        'y_offset': 10,
                        'object_position': 1,
                    })
                except Exception:
                    sheet.write(row, 9, 'QR không hợp lệ', text_format)
            else:
                sheet.write(row, 9, 'Không có QR', text_format)

            row += 1

        workbook.close()
        output.seek(0)

        attachment = self.env['ir.attachment'].sudo().create({
            'name': f'{self.name}.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    # Action tạo mã QR trên đợt học phí
    def action_generate_qr_code_period(self):
        period_ids = self.ids
        tickets = self.mapped('th_tuition_ticket_ids')

        invoices = (
            tickets.mapped('th_invoice_id') |
            tickets.mapped('sale_order_ids.invoice_ids')
        ).filtered(lambda move: move.move_type == 'out_invoice')

        if not invoices:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Không có hóa đơn'),
                    'message': _('Không tìm thấy hóa đơn khách hàng nào trong đợt để tạo mã QR.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }

        period_names = ', '.join(self.mapped('name'))
        ticket_count = len(tickets)

        self.env['account.move'].with_delay(
            description=_("Tạo mã QR cho hóa đơn trong đợt: %(period)s") % {
                'invoice_count': len(invoices),
                'ticket_count': ticket_count,
                'period': period_names,
            },
            identity_key='generate_qr_code_period_%s' % '_'.join(map(str, sorted(period_ids))),
        ).job_generate_qr_code_batch(
            invoices.ids,
            period_ids,
            ticket_count,
        )

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Đang tạo mã QR'),
                'message': _(
                    '%(invoice_count)s hóa đơn / %(ticket_count)s phiếu đã được đưa vào hàng đợi tạo mã QR.'
                ) % {
                    'invoice_count': len(invoices),
                    'ticket_count': ticket_count,
                },
                'type': 'success',
                'sticky': False,
            }
        }