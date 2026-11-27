from odoo import fields, models


class AcademicInstitutions(models.Model):
    _name = "th.academic"
    _description = "Academic Institutions"

    name = fields.Char('Institution Name', required=1)