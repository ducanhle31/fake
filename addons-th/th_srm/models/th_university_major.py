from odoo import fields, models, api


class ThUniversityMajor(models.Model):
    _inherit = "th.university.major"

    th_subject = fields.Many2many('th.subject', string="Môn học")