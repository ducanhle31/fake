import json

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class CheckCondition(models.Model):
    _name = "th.check.condition"
    _description = "Điều kiện check trùng lead"


    name = fields.Char(string="Tên điều kiện", compute="compute_name_check_condition", default="Mới")
    th_date_from = fields.Integer(string="Số ngày liên hệ lần cuối từ")
    th_date_to = fields.Integer(string="đến")
    th_crm_level_id = fields.Many2one(comodel_name="crm.stage", string="Mối quan hệ")
    # th_crm_level_ids = fields.Many2many(comodel_name="crm.stage", string="Mối quan hệ")
    # th_crm_level = fields.Many2one(comodel_name="crm.stage", string="Mối quan hệ")
    th_status_detail_id = fields.Many2one(comodel_name="th.status.detail", domain="[('th_type', '=', 'crm')]", string="Tình trạng gọi")
    th_result = fields.Selection(selection=[('keep', 'Giữ'), ('transfer', 'Chuyển')], string="Kết quả xử lý")
    # th_domain_status_detail = fields.Char(compute='_compute_th_domain_status_detail')

    @api.depends('th_date_from', 'th_date_to')
    def compute_name_check_condition(self):
        for rec in self:
            name = False
            if not rec.th_date_from and rec.th_date_to:
                name = f'Dưới {rec.th_date_to} ngày'
            elif not rec.th_date_to and rec.th_date_from:
                name = f'Từ {rec.th_date_from} ngày'
            else:
                name = f'Từ {rec.th_date_from} - {rec.th_date_to} ngày'
            rec.name = name

# Đặt ràng buộc khoảng ngày cho ma trận
#     @api.constrains('th_date_from', 'th_date_to')
#     def constrains_th_date_to(self):
#         for rec in self:
#             if rec.th_date_from != 0 and rec.th_date_from > rec.th_date_to and rec.th_date_to != 0:
#                 raise ValidationError(_("Đến ngày không thể bé hơn từ ngày"))
#             if not rec.th_date_from and not rec.th_date_to:
#                 raise ValidationError(_("Cần thiết lập đến ngày"))
#             elif rec.th_date_from and rec.th_date_to and self.search([('th_status_detail_id', '=', rec.th_status_detail_id.id),
#                                                   ('th_crm_level_id', '=', rec.th_crm_level_id.id),
#                                                   ('id', '!=', rec.id), ('th_date_to', '>=', rec.th_date_from),
#                                                   ('th_date_from', '<=', rec.th_date_to)]):
#                 raise ValidationError(_("Khoảng thời gian đã bị trùng lặp. Vui lòng kiểm tra lại!"))



    # @api.depends('th_crm_level_id')
    # def _compute_th_domain_status_detail(self):
    #     domain = []
    #     if self.th_crm_level_id:
    #         categ_id = self.env['th.status.category'].search([('th_crm_level_ids','in',self.th_crm_level_id.ids)])
    #         status_detail_id = self.env['th.status.detail'].search([('th_status_category_id', 'in', categ_id.ids)])
    #         domain.append(('id', 'in', status_detail_id.ids))
    #     self.th_domain_status_detail = json.dumps(domain)


