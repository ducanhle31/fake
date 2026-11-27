from odoo import fields, models, api
import json


class AccountMove(models.Model):
    _inherit = "account.move"

    th_profile_status = fields.Selection(string="Tình trạng hồ sơ", related="th_crm_lead_id.th_student_profile_id.th_profile_status", store=True)
