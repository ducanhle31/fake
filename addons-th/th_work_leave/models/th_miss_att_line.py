from odoo import api, fields, models
from datetime import date, timedelta

class ThMissAttLine(models.Model):
    _name = "th.miss.att.line"
    _description = "th.miss.att.line"
    _order = "miss_date"

    employee_id = fields.Many2one('hr.employee')
    miss_date = fields.Date()
    is_miss_checkin = fields.Boolean(default=False)
    is_miss_checkout = fields.Boolean(default=False)
    is_colored = fields.Boolean(compute="_compute_is_colored", store=True)
    is_morning_shift = fields.Boolean()

    @api.depends('miss_date')
    def _compute_is_colored(self):
        for rec in self:
            if not rec.miss_date:
                return
            rec.is_colored = False if rec.miss_date > date.today() - timedelta(days=3) else True