from odoo import fields,models,api
from uuid import uuid4

class ResUsers(models.Model):
    _inherit = 'res.users'

    th_ownership_id = fields.Many2one(comodel_name="th.ownership.unit", string="Đơn vị sở hữu")
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)
    # th_hide_help_icon = fields.Boolean(string='Ẩn icon hướng dẫn', default=False, help='Nếu bật, icon hướng dẫn ở góc phải sẽ không hiển thị trong các phiên làm việc tiếp theo')

    @api.model_create_multi
    def create(self, values_list):
        for values in values_list:
            if not values.get('th_uuid'):
                values['th_uuid'] = str(uuid4())
        return super().create(values_list)