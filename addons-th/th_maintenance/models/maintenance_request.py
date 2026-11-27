import logging

from odoo import api, fields, models
from odoo.exceptions import ValidationError
import json

_logger = logging.getLogger(__name__)

#Model này sử dụng để custom methods truyền value vào trong reports, có thể sử dụng sau này
# class MaintenanceReport(models.AbstractModel):
#     _name = 'report.th_maintenance.report_maintenance_request'  # Trùng với report_name trong XML
#     _description = 'Maintenance Request Report'
#
#     @api.model
#     def _get_report_values(self, docids, data=None):
#         report = self.env['ir.actions.report']._get_report_from_name('th_maintenance.report_maintenance_request')
#         obj = self.env[report.model].browse(docids)
#         _logger.info(obj)
#         return {
#             'docs': obj,  # Truyền dữ liệu sang báo cáo QWeb
#         }

class MaintenanceRequest(models.Model):
    _inherit = "maintenance.request"

    th_maintenance_team_id_domain = fields.Char(compute="_compute_th_maintenance_team_id_domain", readonly=True,
                                                store=False)
    th_technician_user_id_domain = fields.Char(compute="_compute_th_technician_user_id_domain", readonly=True,
                                               store=False)
    th_department_equipment = fields.Char(string="Phòng ban sở hữu thiết bị", compute="_compute_department_equipment",
                                          store=True)

    @api.onchange('equipment_id')
    def onchange_equipment_id(self):
        for rec in self:
            rec.maintenance_team_id = rec.equipment_id.maintenance_team_id
            rec.user_id = rec.equipment_id.technician_user_id

    @api.depends('equipment_id.department_id', 'equipment_id.employee_id.department_id')
    def _compute_department_equipment(self):
        # Tìm phòng ban sở hữu thiết bị
        for record in self:
            if record.equipment_id:
                if record.equipment_id.department_id:
                    record.th_department_equipment = record.equipment_id.department_id.name
                elif record.equipment_id.employee_id and record.equipment_id.employee_id.department_id:
                    record.th_department_equipment = record.equipment_id.employee_id.department_id.name
            else:
                record.th_department_equipment = False

    @api.depends('category_id')
    def _compute_th_maintenance_team_id_domain(self):
        for rec in self:
            rec.th_maintenance_team_id_domain = json.dumps(
                [('id', 'in', rec.category_id.maintenance_team_ids.ids)]
            )

    @api.depends('maintenance_team_id')
    def _compute_th_technician_user_id_domain(self):
        for rec in self:
            rec.th_technician_user_id_domain = json.dumps(
                [('id', 'in', rec.maintenance_team_id.member_ids.ids)]
            )

    def _is_in_progress_stage(self, stage):
        return stage and stage.name == "Đang thực hiện"

    @api.model
    def create(self, vals):
        rec = super(MaintenanceRequest, self).create(vals)
        if rec.equipment_id and rec.stage_id:
            if rec._is_in_progress_stage(rec.stage_id):
                rec.equipment_id.write({'th_is_maintenanced': True})
        return rec

    def write(self, vals):
        old_stage_by_id = {rec.id: rec.stage_id for rec in self}
        old_equipment_by_id = {rec.id: rec.equipment_id for rec in self}

        res = super(MaintenanceRequest, self).write(vals)

        for rec in self:
            old_stage = old_stage_by_id.get(rec.id)
            old_equipment = old_equipment_by_id.get(rec.id)

            new_stage = rec.stage_id
            new_equipment = rec.equipment_id

            if old_stage != new_stage or old_equipment != new_equipment:
                if old_equipment and self._is_in_progress_stage(old_stage):
                    old_equipment.write({'th_is_maintenanced': False})
                if new_equipment and self._is_in_progress_stage(new_stage):
                    new_equipment.write({'th_is_maintenanced': True})
        return res

    @api.constrains('stage_id', 'equipment_id')
    def th_check_fix_request_in_progress(self):
        for rec in self:
            # Phiếu bảo trì ở trạng thái Đang thực hiện và có thiết bị sửa chữa
            if rec.equipment_id and rec._is_in_progress_stage(rec.stage_id):
                in_progress_fix = self.env['th.fix.request'].search([
                    ('th_equipment', '=', rec.equipment_id.id),
                    ('state', '=', 'in_progress')
                ], limit=1)
                if in_progress_fix:
                    raise ValidationError("Thiết bị đang được sửa chữa!")
