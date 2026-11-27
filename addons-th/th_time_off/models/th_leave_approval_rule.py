from odoo import api, fields, models


class ThLeaveApprovalRule(models.Model):
    _name = 'th.leave.approval.rule'
    _description = 'Quy tắc phê duyệt nghỉ phép'
    _order = 'sequence, id'

    name = fields.Char(string='Tên quy tắc', required=True)
    min_days = fields.Float(string='Số ngày nghỉ tối thiểu', required=True)
    max_days = fields.Float(string='Số ngày nghỉ tối đa', required=True)
    management_code = fields.Char(string='Mã quản lý')
    sequence = fields.Integer(string='Thứ tự')
