from odoo import fields, models, api
from odoo.exceptions import ValidationError


class HrWorkEntryType(models.Model):
    _inherit = 'hr.work.entry.type'

    leave_type_ids = fields.One2many(domain="[('th_pay_wage', '=', True)]")
    th_is_resource_calendar_leave = fields.Boolean(string="Nghỉ lễ",
                                                   default=False)

    @api.constrains('th_is_resource_calendar_leave')
    def _check_unique_resource_calendar_leave(self):
        for record in self:
            if record.th_is_resource_calendar_leave:
                existing = self.search([
                    ('th_is_resource_calendar_leave', '=', True),
                    ('id', '!=', record.id)
                ])
                if existing:
                    raise ValidationError("Chỉ có thể có một loại công việc được đánh dấu là nghỉ lễ.")

    @api.constrains('th_is_resource_calendar_leave', 'is_leave')
    def _check_leave_type_consistency(self):
        for record in self:
            if record.th_is_resource_calendar_leave and record.is_leave:
                raise ValidationError(
                    "Một loại công việc không thể vừa là 'Nghỉ lễ' vừa là 'Nghỉ phép'. Vui lòng chỉ chọn một trong hai.")
