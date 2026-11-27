# -*- coding: utf-8 -*-
from odoo import fields, models, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    th_origin_id = fields.Many2one('th.origin', string="Đơn vị sử dụng")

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

    def _prepare_invoice(self):
        invoice_vals = super(SaleOrder, self)._prepare_invoice()
        invoice_vals.update({
            'th_origin_id': self.th_origin_id.id,
            'th_request_invoice': self.th_request_invoice,
            'th_vat_type': self.th_vat_type,
            'th_buyer_name': self.th_buyer_name,
            'th_company_name': self.th_company_name,
            'th_vat_number': self.th_vat_number,
            'th_budget_unit_code': self.th_budget_unit_code,
            'th_company_address': self.th_company_address,
            'th_personal_address': self.th_personal_address,
            'th_invoice_email': self.th_invoice_email,
            'th_phone_number': self.th_phone_number,
            'th_citizen_id': self.th_citizen_id,
            'th_vat_payment_method': self.th_vat_payment_method,
        })
        return invoice_vals

    def write(self, vals):
        res = super(SaleOrder, self).write(vals)
        # Dong bo thong tin VAT sang Account Move lien quan
        vat_fields = [
            'th_request_invoice', 'th_vat_type', 'th_buyer_name',
            'th_phone_number', 'th_invoice_email', 'th_vat_payment_method',
            'th_company_name', 'th_vat_number', 'th_budget_unit_code',
            'th_company_address', 'th_citizen_id', 'th_personal_address'
        ]
        
        # Kiem tra xem co truong VAT nao thay doi khong
        sync_vals = {f: vals[f] for f in vat_fields if f in vals}
        
        if sync_vals and not self._context.get('th_sync_vat'):
            for order in self:
                if order.invoice_ids:
                    order.invoice_ids.with_context(th_sync_vat=True).write(sync_vals)
        return res
