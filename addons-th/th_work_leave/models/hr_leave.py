from odoo import api, fields, models, _


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    def _get_number_of_days(self, date_from, date_to, employee_id):
        days = super(HrLeave, self)._get_number_of_days(date_from, date_to, employee_id)
        days = self._get_number_of_days_change(date_from, date_to, employee_id)
        return days
