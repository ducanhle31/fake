# -*- coding: utf-8 -*-
from odoo import fields, models


class HrPayslipInput(models.Model):
	_inherit = 'hr.payslip.input'

	th_quantity = fields.Float(string='Số lượng')
