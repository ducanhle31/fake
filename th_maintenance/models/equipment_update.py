from odoo import models, fields, api


class ThEquipmentUpdate(models.Model):
    _name = 'th.equipment.update'
    _description = 'Lịch sử cập nhật thông số thiết bị'
    _order = 'th_date_update desc, id desc'

    th_equipment_id = fields.Many2one(
        'maintenance.equipment',
        string="Thiết bị",
        required=True,
        ondelete='cascade'
    )

    th_specification_type = fields.Many2one(
        'th.specification.type',
        string="Loại thông số",
        domain="[('id', 'in', th_equipment_spec_ids)]",
        required=True
    )

    th_specification_line_id = fields.Many2one(
        'th.specification.line',
        string="Thông số",
        domain="[('specification_type_id', '=', th_specification_type)]"
    )

    th_equipment_spec_ids = fields.Many2many(
        'th.specification.type',
        compute='_compute_equipment_spec_ids',
        store=False
    )

    th_update_detail = fields.Text(string="Chi tiết cập nhật")
    th_date_update = fields.Date(
        string="Ngày cập nhật",
        required=True,
        default=fields.Date.context_today
    )
    # th_is_first = fields.Boolean(string="Là ban đầu", index=True, default=True)

    @api.depends('th_equipment_id')
    def _compute_equipment_spec_ids(self):
        for rec in self:
            rec.th_equipment_spec_ids = rec.th_equipment_id.category_id.th_specifications_ids

    # Reset th_specification_line_id để tránh dữ liệu không hợp lệ
    @api.onchange('th_specification_type')
    def _onchange_th_specification_type(self):
        for rec in self:
            rec.th_specification_line_id = False
