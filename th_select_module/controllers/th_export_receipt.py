import base64
from io import BytesIO
from zipfile import ZipFile

from odoo import http
from odoo.http import request, content_disposition

class ReceiptExportController(http.Controller):

    @http.route('/receipt/export/<int:rec_id>', type='http', auth='user')
    def export_receipt(self, rec_id):
        rec = request.env['th.receipt.expenditure.book'].browse(rec_id)
        if not rec.exists():
            return request.not_found()

        file_data = rec._generate_receipt_file()
        filename = f"{rec.name}.docx"

        return request.make_response(
            file_data,
            headers=[
                ('Content-Type', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'),
                ('Content-Disposition', content_disposition(filename))
            ]
        )

    @http.route('/receipt/export/multi', type='http', auth='user')
    def export_receipt_multi(self, ids=None):
        if not ids:
            return request.not_found()

        ids = [int(x) for x in ids.split(",")]
        records = request.env['th.receipt.expenditure.book'].browse(ids)

        zip_buffer = BytesIO()
        with ZipFile(zip_buffer, 'w') as zf:
            for rec in records:
                file_data = rec._generate_receipt_file()
                filename = f"{rec.name or 'receipt'}.docx"
                zf.writestr(filename, file_data)

        zip_content = zip_buffer.getvalue()

        return request.make_response(
            zip_content,
            headers=[
                ('Content-Type', 'application/zip'),
                ('Content-Disposition', content_disposition('receipts.zip'))
            ]
        )