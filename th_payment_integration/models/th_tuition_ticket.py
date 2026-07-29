from odoo import fields, models, api

class TuitionTicket(models.Model):
    _inherit = 'th.tuition.ticket'

    th_invoice_id = fields.Many2one('account.move', string='Hóa đơn')
    th_qr_code = fields.Binary(related='th_invoice_id.th_qr_code_invoice', string="Mã QR thanh toán", readonly=True, store=True)

    def action_generate_qr_code_ticket(self):
        self.ensure_one()

        invoice = self.th_invoice_id
        if not invoice:
            return True

        journal = invoice.th_journal_id
        gateway = journal.th_payment_gateway_id if journal else None
        if gateway:
            gateway.create_qr_code_request(invoice)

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
