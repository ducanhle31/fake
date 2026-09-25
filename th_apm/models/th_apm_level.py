from odoo import fields, models, api, exceptions
from uuid import uuid4


class APMLevel(models.Model):
    _name = "th.apm.level"
    _description = "Mối quan hệ b"
    _rec_name = "name"
    _order = 'th_sequence asc'

    name = fields.Char(string="Tên", required=True)
    th_sequence = fields.Integer(string="", default=1)
    th_last_status = fields.Boolean(string="Trạng thái cuối")
    th_first_status = fields.Boolean(string="Trạng thái đầu")
    th_status_after_sales_care = fields.Boolean(string="Trạng thái sau bán hàng")
    th_description = fields.Char(string="Mô tả")
    is_after_sale = fields.Boolean(string="mối quan hệ cơ hội sau bán")
    th_vstep_status = fields.Boolean(string="Trạng vstep")
    th_can_create_order = fields.Boolean(string="Cho phép tạo đơn hàng",default= False, help="Khi tích chọn, cơ hội ở level này sẽ hiển thị nút tạo đơn hàng")
    th_origin_ids = fields.Many2many(
        'th.origin',
        'th_status_origin_rel',
        'status_category_id',
        'origin_id',
        string="Dòng vvvvvvvvsản phẩm",
    )
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Sinh UUID cho bản ghi mới nếu chưa có
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
        return super().create(vals_list)

    @api.constrains('th_last_status')
    def _check_last_status_unique_to_type(self):
        for rec in self:
            if rec.th_last_status and self.search([('th_last_status', '=', True), ('id', '!=', rec.id)], limit=1):
                raise exceptions.ValidationError('Chỉ được có một trạng thái đầu và một trạng thái cuối')

    @api.constrains('th_first_status')
    def _check_first_status_unique_to_type(self):
        for rec in self:
            if rec.th_first_status and self.search([('th_first_status', '=', True), ('id', '!=', rec.id)], limit=1):
                raise exceptions.ValidationError('Chỉ được có một trạng thái đầu và một trạng thái cuối')

    # mỗi dòng sản phẩm (th_origin_ids) chỉ được chứa duy nhất một bản ghi
    @api.constrains('name', 'th_origin_ids')
    def _check_name_uniq(self):
        for rec in self:
            for origin in rec.th_origin_ids:
                domain = [
                    ('name', '=', rec.name),
                    ('id', '!=', rec.id),
                    ('th_origin_ids', 'in', [origin.id])
                ]
                if self.search_count(domain) > 0:
                    raise exceptions.ValidationError(
                        "Tên '%s' đã tồn tại trong dòng sản phẩm '%s'." % (rec.name, origin.name)
                    )
