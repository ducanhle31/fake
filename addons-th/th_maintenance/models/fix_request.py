from odoo import models, fields, api
from odoo.exceptions import ValidationError


class FixRequest(models.Model):
    _name = 'th.fix.request'
    _description = 'Yêu cầu sửa chữa'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Lý do hỏng', tracking=True, required=True)
    th_partner_email = fields.Char(related='th_employee_id.th_email', string='Email', store=False)
    th_partner_phone = fields.Char(related='th_employee_id.work_phone', string='Số điện thoại', store=False)
    th_estimated_deadline = fields.Datetime(string="Deadline Dự Kiến")
    th_department_equipment = fields.Char(string="Phòng ban sở hữu thiết bị", compute="_compute_department_equipment",
                                          store=True)
    th_repair_company = fields.Char(string="Đơn vị sửa chữa ngoài")
    th_reason = fields.Html(string="Lý do", help="Nhập lý do hỗ trợ.")

    th_priority = fields.Selection(
        selection=[
            ('0', 'Thấp'),
            ('1', 'Trung bình'),
            ('2', 'Cao'),
            ('3', 'Khẩn cấp')

        ],
        string="Độ Ưu Tiên",
        default='1',
        tracking=True
    )
    th_allocation_unit = fields.Selection([
        ('internal', 'Nội bộ kỹ thuật của công ty'),
        ('external', 'Sửa chữa bên ngoài')
    ], string="Phân Bổ Đơn Vị", default='internal', tracking=True)
    state = fields.Selection([
        ('new', 'Đề Nghị Mới'),
        ('in_progress', 'Đang Thực Hiện'),
        ('support', 'Cần hỗ trợ'),
        ('repaired', 'Đã Sửa'),
        ('scrap', 'Hỏng')
    ], string="Trạng Thái", default='new', tracking=True)

    th_equipment = fields.Many2one('maintenance.equipment', string="Thiết bị sửa chữa", tracking=True, required=True)
    th_employee_id = fields.Many2one('hr.employee', string='Khách hàng', tracking=True, required=True)
    th_user_id = fields.Many2one('res.users', string='Phân công cho', required=True)
    th_attachment_ids = fields.Many2many('ir.attachment', string="Tệp Đính Kèm")


    @api.depends('th_equipment.department_id', 'th_equipment.employee_id.department_id')
    def _compute_department_equipment(self):
        # Tìm phòng ban sở hữu thiết bị
        for record in self:
            if record.th_equipment:
                if record.th_equipment.department_id:
                    record.th_department_equipment = record.th_equipment.department_id.name
                elif record.th_equipment.employee_id and record.th_equipment.employee_id.department_id:
                    record.th_department_equipment = record.th_equipment.employee_id.department_id.name
            else:
                record.th_department_equipment = False

    @api.onchange('th_allocation_unit')
    def _onchange_th_allocation_unit(self):
        if self.th_allocation_unit != 'external':
            self.th_repair_company = False

    @api.onchange('th_employee_id')
    def _onchange_employee_id(self):
        self.th_equipment = False

    def get_state_display(self):
        for record in self:
            return dict(self._fields['state'].selection).get(record.state, record.state)

    '''Hàm chung cập nhật trường đánh dấu "Đang sửa chữa" của tài sản'''
    def _sync_equipment_repair_state(self):
        for rec in self:
            if rec.state in ('in_progress', 'support'):
                rec.th_equipment.write({ 'th_is_repaired': True })
            elif rec.state == 'scrap':
                rec.th_equipment.write({
                    'th_is_repaired': False,
                    'th_equipment_states': 'damaged'
                })
            else:
                rec.th_equipment.write({ 'th_is_repaired': False })

    @api.model_create_multi
    def create(self, vals_list):
        recs = super(FixRequest, self).create(vals_list)
        recs._sync_equipment_repair_state()
        return recs

    def write(self, vals):
        old_equipment = self.mapped('th_equipment')
        res = super(FixRequest, self).write(vals)
        new_equipment = self.mapped('th_equipment')

        # Những tài sản không liên quan nữa thì bỏ đánh dấu
        (old_equipment - new_equipment).write({'th_is_repaired': False})

        self._sync_equipment_repair_state()
        return res

    def unlink(self):
        equipments = self.mapped('th_equipment')
        res = super().unlink()
        equipments.write({'th_is_repaired': False})
        return res

    @api.constrains('state', 'th_equipment')
    def th_check_maintenance_in_progress(self):
        for rec in self:
            # Phiếu sửa chữa ở trạng thái Đang thực hiện và có thiết bị sửa chữa
            if rec.state == 'in_progress' and rec.th_equipment:
                in_progress_maintenance = self.env['maintenance.request'].search([
                    ('equipment_id', '=', rec.th_equipment.id),
                    ('stage_id.th_is_in_progress', '=', True)
                ], limit=1)
                if in_progress_maintenance:
                    raise ValidationError("Thiết bị đang được bảo trì!")
