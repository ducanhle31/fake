from uuid import uuid4
from odoo import models, fields, api, _, exceptions
from odoo.exceptions import ValidationError

class CrmStage(models.Model):
    _inherit = 'crm.stage'


    th_quotation_and_profiles = fields.Boolean(string="Báo giá và hồ sơ")
    th_type = fields.Selection(selection=[('crm', 'CRM'), ('ccs', 'CSKH')], string="Loại")
    th_auto = fields.Boolean(string="Là giao đoạn auto")
    th_stage_b2b_id = fields.Integer("Id mối quan hệ B2B", copy=False)
    th_auto_move_into_warehouse = fields.Boolean(string="Tự động chuyển vào kho")
    th_required_fill = fields.Boolean(string="Bắt buộc điền")
    th_uuid = fields.Char(string="UUID", copy=False, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Sinh UUID cho bản ghi mới nếu chưa có
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
        return super().create(vals_list)

    @api.model
    def action_active_stage(self):
        for rec in self.search([]):
            rec.unlink()

    @api.constrains('name')
    def th_check_name(self):
        for rec in self:
            if self.search_count(
                    [('name', 'in', ['True', rec.name]), ('id', '!=', rec.id)]) > 0:
                raise ValidationError("Tên giai đoạn %s đã tồn tại." % rec.name)

    @api.constrains('is_won')
    def th_check_is_won(self):
        for rec in self:
            if self.search_count(
                    [('is_won', '=', True), ('id', '!=', rec.id), ('th_type', '=', rec.th_type)]) > 0 and rec.is_won:
                raise ValidationError("Đã có trạng thái cuối")
