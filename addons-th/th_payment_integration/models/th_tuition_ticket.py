from odoo import fields, models, api, _
from odoo.exceptions import UserError

class TuitionTicket(models.Model):
    _inherit = 'th.tuition.ticket'

    th_invoice_id = fields.Many2one('account.move', string='Hóa đơn')
    th_qr_code = fields.Binary(related='th_invoice_id.th_qr_code_invoice', string="Mã QR thanh toán", readonly=True, store=True)

    def action_generate_qr_code_ticket(self):
        self.ensure_one()

        invoice = self.th_invoice_id
        if not invoice and self.sale_order_ids:
            invoices = self.sale_order_ids.mapped('invoice_ids').filtered(
                lambda m: m.move_type == 'out_invoice' and m.state != 'cancel'
            )
            if invoices:
                invoice = invoices[0]
                # sudo(): gán ngầm th_invoice_id, user thường không có ACL write trên phiếu học phí.
                self.sudo().write({'th_invoice_id': invoice.id})

        if not invoice:
            return True

        journal = invoice.th_journal_id
        # sudo(): th_secret_key bị giới hạn groups='base.group_system', cần sudo() để đọc gateway.
        gateway = journal.sudo().th_payment_gateway_id if journal else None
        if not gateway:
            raise UserError(_("Hóa đơn (%s) chưa được cấu hình Cổng thanh toán trong sổ nhật ký.") % invoice.name)

        # sudo(): th_secret_key bị giới hạn groups='base.group_system', cần sudo() để ký số và gọi API.
        gateway.sudo().create_qr_code_request(invoice)
        if invoice.th_qr_code_invoice and self.th_qr_code != invoice.th_qr_code_invoice:
            # sudo(): gán ảnh QR ngầm vào phiếu, user thường không có ACL write trên record này.
            self.sudo().write({'th_qr_code': invoice.th_qr_code_invoice})

        return True
    
    def download_qr_image(self):
        self.ensure_one()
        if not self.th_qr_code:
            return True

        filename = f"{self.th_partner_id.name}.png"

        return {
            'type': 'ir.actions.act_url',
            'url': (
                f"/web/content/th.tuition.ticket/{self.id}/th_qr_code"
                f"?download=true&filename={filename}"
            ),
            'target': 'self',
        }
