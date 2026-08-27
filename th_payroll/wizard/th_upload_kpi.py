# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
import xlrd
import base64
from datetime import datetime, timedelta
from odoo.exceptions import ValidationError
from odoo.http import request, Response


class ImportKpiWizard(models.TransientModel):
    _name = 'th.import.kpi'
    _description = 'Import kpi'

    th_hr_payslip_run_id = fields.Many2one('hr.payslip.run', string="Đợt trả lương")

    def action_import_kpi(self):
        request.future_response.set_cookie('payslip_run', f'{self.th_hr_payslip_run_id.id}')
        return {
            'type': 'ir.actions.client',
            'tag': 'import',
            'name': _('Nhập Lương KPI'),
            'params': {
                'context': self.env.context,
                'model': 'th.kpi',
            }
        }
