# -*- coding: utf-8 -*-
from odoo import api, fields, models, _

class MaintenanceEquipment(models.Model):
    _inherit = 'hr.applicant'

    th_note = fields.Html("Notes")