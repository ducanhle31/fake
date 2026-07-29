from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
class ThLevelCondition(models.Model):
    _name = "th.level.condition"
    _description = "Điều kiện chuyển level tự động"


    # name = fields.Char(string="Tên điều kiện")
    th_type_condition = fields.Selection(selection=[('no_order', 'Chưa có đơn hàng'),
                                                    # ('unpaid_order', 'Đơn hàng chưa thanh toán'),
                                                    # ('partial_payment', 'Thanh toán một phần'),
                                                    # ('paid_full', 'Đã thanh toán đủ'),
                                                    # ('handed_over_fees', 'Đã nộp lệ phí'),
                                                    ('handed_over_partial_tuition', 'Đã nộp lệ phí,học phí một phần'),
                                                    ('handed_over_full', 'Đã nộp đủ HP, LP'),], string="Điều kiện", required=True)
    # th_no_profile = fields.Boolean(string="Chưa có hồ sơ")
    # th_missing_profile = fields.Boolean(string="Hồ sơ thiếu")
    # th_enough_profile = fields.Boolean(string="Hồ sơ đủ")
    # th_handed_over_profile = fields.Boolean(string="Đã bàn giao hồ sơ đủ")
    th_admission_decision = fields.Boolean(string="Quyết định trúng tuyển")
    # th_eligibility_for_admission = fields.Boolean(string="Đủ điều kiện nhập học")
    th_crm_level = fields.Many2one(comodel_name="crm.stage", string="Mối quan hệ", domain="[('th_type', '=', 'crm'),('th_auto', '=', True)]")
    th_enrollment_list = fields.Boolean(string="Danh sách khai giảng")

    @api.constrains('th_crm_level')
    def _check_level(self):
        for rec in self:
            if rec.th_crm_level:
                exist_level = self.env['th.level.condition'].search([('id', '!=', rec.id), ('th_crm_level', '=', rec.th_crm_level.id)])
                if exist_level:
                    raise ValidationError("Mối quan hệ này đã được chọn! Hãy chọn mối quan hệ khác!")

