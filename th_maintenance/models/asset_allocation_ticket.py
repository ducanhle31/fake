from odoo import fields, models, api, _
from odoo.exceptions import ValidationError

from .. import data

class AssetAllocationTicket(models.Model):
    _name = 'th.asset.allocation.ticket'
    _description = "Phiếu cấp phát tài sản"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _locked_fields_after_confirm = {
        'name',
        'description',
        'th_type',
        'th_used_by',
        'th_employee_id',
        'th_employee_code',
        'th_department_id',
        'th_used_floor',
        'th_maintenance_equipment_ids',
    }

    name = fields.Char(string="Tên phiếu", required=True, index=True)
    description = fields.Text(string="Mô tả")

    state = fields.Selection([
        ('draft', 'Mới'),
        ('confirm', 'Xác nhận'),
        ('cancel', 'Hủy')
    ], string="Trạng thái phiếu",  default='draft', tracking=True)

    th_type = fields.Selection([
        ('handover', 'Bàn giao'),
        ('borrow', 'Cấp mượn')
    ], string="Loại phiếu", required=True)

    th_used_by = fields.Selection([
        ('department', "Phòng ban"),
        ('employee', 'Nhân viên')
    ], string="Được dùng bởi", default='employee', required=True)

    th_employee_id = fields.Many2one('hr.employee', string="Nhân viên sử dụng", tracking=True)
    th_employee_code = fields.Char(string="Mã nhân viên", compute='_compute_equipment_assign', store=True)
    th_department_id = fields.Many2one('hr.department', string="Phòng ban sử dụng",
                                       compute='_compute_equipment_assign', store=True, tracking=True)
    th_used_floor = fields.Selection(data.constants.FLOOR_STATES, string="Tầng sử dụng")
    th_maintenance_equipment_ids = fields.Many2many('maintenance.equipment', required=True, string="Tài sản cấp phát", tracking=True)
    th_current_asset_ids = fields.Many2many('maintenance.equipment',
                                            string="Tài sản nhân viên đang sử dụng",
                                            compute='_compute_current_asset_ids',
                                            store=False)
    th_confirmed_date = fields.Date(string="Ngày xác nhận")

    @api.depends('th_employee_id', 'th_used_by')
    def _compute_equipment_assign(self):
        for equipment in self:
            if equipment.th_used_by == 'employee':
                equipment.th_employee_id = equipment.th_employee_id
                equipment.th_employee_code = equipment.th_employee_id.registration_number
                equipment.th_department_id = equipment.th_employee_id.department_id
            elif equipment.th_used_by == 'department':
                equipment.th_employee_id = False
                equipment.th_employee_code = False
                equipment.th_department_id = equipment.th_department_id
            else:
                equipment.th_employee_id = equipment.employee_id
                equipment.th_employee_code = equipment.employee_id.registration_number
                equipment.th_department_id = equipment.th_employee_id.department_id

    @api.depends('th_employee_id', 'th_department_id')
    def _compute_current_asset_ids(self):
        for rec in self:
            if rec.th_employee_id:
                rec.th_current_asset_ids = self.env['maintenance.equipment'].search([
                    ('employee_id', '=', rec.th_employee_id.id)
                ])
            elif rec.th_department_id and not rec.th_employee_id:
                rec.th_current_asset_ids = self.env['maintenance.equipment'].search([
                    ('department_id', '=', rec.th_department_id.id)
                ])
            else:
                rec.th_current_asset_ids = [(5, 0, 0)]

    @api.constrains('th_maintenance_equipment_ids')
    def _check_maintenance_equipment_ids(self):
        for rec in self:
            if not rec.th_maintenance_equipment_ids:
                raise ValidationError(
                    _('Phiếu cấp phát phải có ít nhất một tài sản trong danh sách "Tài sản cấp phát".')
                )

    def write(self, vals):
        blocked_fields = self._locked_fields_after_confirm.intersection(vals.keys())
        if blocked_fields:
            locked_records = self.filtered(lambda rec: rec.state in ('confirm', 'cancel'))
            if locked_records:
                raise ValidationError(
                    _('Phiếu đã xác nhận/hủy không được phép chỉnh sửa thông tin.')
                )
        # Logic chặn nhân sự bình thường sửa nội dung phiếu chỉ được phép sửa Trạng thái phiếu
        if not self.env.user.has_group('th_maintenance.group_equipment_leader'):
            allowed_fields = {'state', 'th_confirmed_date'}
            if any(key not in allowed_fields for key in vals.keys()):
                raise ValidationError(
                    'Bạn là nhân sự chỉ được phép thao tác Xác nhận phiếu, không có quyền chỉnh sửa các thông tin khác.')
        return super().write(vals)

    def action_confirm(self):
        for rec in self:
            if not rec.th_maintenance_equipment_ids:
                raise ValidationError(
                    _('Không thể xác nhận phiếu khi chưa có tài sản cấp phát.')
                )
            rec.state = 'confirm'
            rec.th_confirmed_date = fields.Date.context_today(self)

            new_eq_state = 'assigned' if rec.th_type == 'handover' else 'borrowed'
            if rec.th_maintenance_equipment_ids:
                rec.th_maintenance_equipment_ids.sudo().write({
                    'th_equipment_states': new_eq_state, # Trạng thái
                    'equipment_assign_to': rec.th_used_by, # Được dùng bởi
                    'employee_id': rec.th_employee_id.id if rec.th_used_by == 'employee' else False, # NV sử dụng
                    'department_id': rec.th_department_id.id, # Phòng ban sử dụng
                    'th_used_room': rec.th_used_floor if rec.th_used_floor else False # Tầng sử dụng
                })
                # Tự động gán nhân viên sử dụng làm người theo dõi của tài sản đó
                if rec.th_used_by == 'employee' and rec.th_employee_id:
                    partner = rec.th_employee_id.user_id.partner_id
                    if partner:
                        rec.th_maintenance_equipment_ids.message_subscribe(partner_ids=partner.ids)

    def action_cancel(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'cancel'
