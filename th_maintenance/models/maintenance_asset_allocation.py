from odoo import models, fields, api


class AssetAllocation(models.Model):
    _name = 'th.asset.allocation'
    _description = 'Cấp phát tài sản'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'th_request_owner_id'

    th_sector = fields.Char(string="Lĩnh vực")
    th_category_asset = fields.Char(string="Danh mục")
    th_product_info = fields.Html(string="Mô tả")

    th_request_owner_id = fields.Many2one('res.users', string="Người yêu cầu")
    th_department_id = fields.Many2one('hr.department', string="Phòng ban", compute='_compute_department', store=True)
    state_id = fields.Many2one(
        'th.asset.state',
        string="Trạng thái",
        tracking=True,
    )
    th_equipment_id = fields.Many2one('maintenance.equipment', string='Trang thiết bị')
    th_partner_id = fields.Many2one(related='th_equipment_id.partner_id', string="Nhà cung cấp", readonly=True)
    th_partner_ref = fields.Char(related='th_equipment_id.partner_ref', string="Mã nhà cung cấp", readonly=True)
    th_model = fields.Char(related='th_equipment_id.model', string="Model", readonly=True)
    th_serial_no = fields.Char(related='th_equipment_id.serial_no', string="Serial No", readonly=True)
    th_effective_date = fields.Date(related='th_equipment_id.effective_date', string="Ngày hiệu lực", readonly=True)
    th_cost = fields.Float(related='th_equipment_id.cost', string="Giá vốn", readonly=True)
    th_warranty_date = fields.Date(related='th_equipment_id.warranty_date', string="Ngày hết hạn bảo hành", readonly=True)
    th_equipment_code = fields.Char(string='Mã tài sản', related='th_equipment_id.th_default_code')
    th_equipment_category = fields.Many2one('maintenance.equipment.category', string='Nhóm thiết bị' , related='th_equipment_id.category_id')
    th_specification_line_ids = fields.One2many(comodel_name='th.specification.line',
                                                inverse_name='th_asset_allocation',
                                                string="Thông số kỹ thuật",
                                                related='th_equipment_id.th_specification_line_ids')
    th_employee_id = fields.Many2one('hr.employee', string='Nhân viên', related='th_equipment_id.employee_id')
    th_department_equipment_id = fields.Many2one('hr.department', string='Phòng ban sở hữu thiết bị', related='th_equipment_id.department_id')
    # th_damage_confirmed = fields.Boolean(string="Xác nhận hỏng", related='th_equipment_id.th_damage_confirmed')

    @api.depends('th_request_owner_id')
    def _compute_department(self):
        for record in self:
            employee = self.env['hr.employee'].search([('user_id', '=', record.th_request_owner_id.id)], limit=1)
            record.th_department_id = employee.department_id.id if employee else False
