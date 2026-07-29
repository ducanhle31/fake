# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ThCustomApprovalCategoryApprover(models.Model):
    _name = 'th.custom.approval.category.approver'
    _description = 'Người duyệt danh mục phê duyệt'
    _rec_name = 'th_user_id'
    _order = 'th_sequence'

    th_sequence = fields.Integer('Thứ tự', default=10)
    th_category_id = fields.Many2one(
        'th.custom.approval.category', string='Danh mục phê duyệt', 
        ondelete='cascade', required=True)
    company_id = fields.Many2one('res.company', related='th_category_id.company_id')
    th_user_id = fields.Many2one(
        'res.users', string='Người dùng', ondelete='cascade', required=True,
        check_company=True, domain="[('company_ids', 'in', company_id), ('id', 'not in', th_existing_user_ids)]")
    th_required = fields.Boolean(default=False, string='Bắt buộc')
    th_existing_user_ids = fields.Many2many('res.users', compute='_compute_existing_user_ids')

    @api.depends('th_category_id')
    def _compute_existing_user_ids(self):
        for record in self:
            record.th_existing_user_ids = record.th_category_id.th_approver_ids.th_user_id
