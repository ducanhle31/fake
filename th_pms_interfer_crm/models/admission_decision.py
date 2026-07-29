import xlsxwriter
import os
from odoo import fields,models, api, _, tools
import xlrd
import base64
import json
from odoo.modules.module import get_resource_path
from odoo.exceptions import ValidationError


class AdmissionDecision(models.Model):
    _inherit = "th.admission.decision"


    def th_action_confirm(self):
        res = super().th_action_confirm()
        for rec in self:
            # lấy lại các lead vừa được xử lý ở hàm gốc
            for lead in self.env['crm.lead'].sudo().search([('th_decision_id', '=', rec.id)]):
                if lead.th_student_profile_id:
                    lead.th_student_profile_id.sudo().write({
                        'th_decision_name': rec.name,
                        'th_decision_date': rec.th_decision_date,
                        'th_student_code': lead.th_student_code or False,
                    })
        return res
