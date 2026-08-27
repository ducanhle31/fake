from odoo import models, fields, api

class AccountMove(models.Model):
    _inherit = 'account.move'

    th_is_web_order = fields.Boolean(related='th_apm_lead_id.th_ecommerce_platform', string="Đơn hàng từ web", store=True)
    th_invoice_type  = fields.Selection(
        selection=[
            ("personal_invoice", "Hóa đơn thuộc cá nhân"),
            ("company_invoice", "Hóa đơn thuộc công ty"),
        ],
        string="Loại hóa đơn",
        store=True
    )
    th_personal_cccd = fields.Char(string="Căn cước công dân", help="Trường căn cước công dân của yêu cầu hóa đơn VAT nếu học viên muốn xuất hóa đơn cá nhân")
    th_personal_address = fields.Char(string="Địa chỉ của khách", help="Trường địa chỉ của yêu cầu hóa đơn VAT nếu học viên muốn xuất hóa đơn cá nhân")
    th_company_name = fields.Char(string="Tên công ty", help="Trường tên công ty của yêu cầu hóa đơn VAT nếu khách muốn xuất hóa đơn về công ty/đơn vị công tác")
    th_company_address = fields.Char(string="Địa chỉ công ty", help="Trường tên công ty của yêu cầu hóa đơn VAT nếu khách muốn xuất hóa đơn về công ty/đơn vị công tác")
    th_company_tax = fields.Char(string="Mã thuế công ty", help="Trường mã thuế công ty của yêu cầu hóa đơn VAT nếu khách muốn xuất hóa đơn về công ty/đơn vị công tác")
    th_is_invoice_exported = fields.Boolean(string="Đã xuất hóa đơn", default=False, store=True)

    def action_is_invoices_exported(self):
        for rec in self:
            if rec.th_is_web_order:
                rec.th_is_invoice_exported = True
