# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ThCustomApprovalProductLine(models.Model):
    _name = 'th.custom.approval.product.line'
    _description = 'Dòng sản phẩm phê duyệt'

    _check_company_auto = True

    th_approval_request_id = fields.Many2one('th.custom.approval.request', required=True)
    th_description = fields.Char(
        "Mô tả", required=True,
        compute="_compute_description", store=True, readonly=False, precompute=True)
    company_id = fields.Many2one(
        string='Công ty', related='th_approval_request_id.company_id',
        store=True, readonly=True, index=True)
    th_product_id = fields.Many2one('product.product', string="Sản phẩm", check_company=True)
    th_product_uom_id = fields.Many2one(
        'uom.uom', string="Đơn vị đo",
        compute="_compute_product_uom_id", store=True, readonly=False, precompute=True,
        domain="[('category_id', '=', th_product_uom_category_id)]")
    th_product_uom_category_id = fields.Many2one(related='th_product_id.uom_id.category_id')
    th_quantity = fields.Float("Số lượng", default=1.0)

    @api.depends('th_product_id')
    def _compute_description(self):
        for line in self:
            line.th_description = line.th_product_id.display_name

    @api.depends('th_product_id')
    def _compute_product_uom_id(self):
        for line in self:
            line.th_product_uom_id = line.th_product_id.uom_id
