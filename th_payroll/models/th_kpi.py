from odoo import fields, models, api, exceptions, _
from datetime import datetime
from odoo.http import request, Response


class ThKpi(models.Model):
    _name = 'th.kpi'
    _description = 'TH KPI'

    th_employee = fields.Many2one('hr.employee', string='Employee', required=1)
    th_kpi_type = fields.Many2one('th.kpi.type', string='KPI Type', required=1)
    th_amount = fields.Monetary('Amount')
    th_login = fields.Char(related='th_employee.work_email', string='Email')
    th_month = fields.Char('Month (month/year)', required=1)
    currency_id = fields.Many2one('res.currency', readonly=True, default=lambda x: x.env.company.currency_id)
    th_registration_number = fields.Char(string='Registration Number of the Employee')
    th_qty = fields.Float('Quantity', default=1.0, digits=(16, 0))
    th_total = fields.Monetary('Total', compute='compute_th_total')
    th_hr_payslip_id = fields.Many2one(comodel_name="hr.payslip", string='Phiếu lương')

    @api.constrains('th_month')
    def _check_th_month(self):
        monthYear = self.th_month.split('/')
        if len(monthYear) != 2:
            raise exceptions.ValidationError(_('Invalid Month format (mm/yyyy)'))
        try:
            month = int(monthYear[0])
            year = int(monthYear[1])
        except:
            raise exceptions.ValidationError(_('month/year format error'))
        if not (isinstance(month, int) or isinstance(year, int)):
            raise exceptions.ValidationError(_('month/year format error'))
        if month <= 0 or month > 12 or year < 2000:
            raise exceptions.ValidationError(_('month/year format error'))

    @api.constrains('th_amount')
    def _check_amount(self):
        if self.th_amount and self.th_amount < 0:
            raise exceptions.ValidationError(_('Amount cannot be negative'))

    def format_th_month(self, th_month):
        monthYear = th_month.split('/')
        try:
            month = int(monthYear[0])
            year = int(monthYear[1])
            if month < 10:
                return '0%s/%s' %(month, year)
            else:
                return '%s/%s' %(month, year)
        except:
            raise exceptions.ValidationError(_('month/year format error'))

    @api.model_create_multi
    def create(self, vals_list):
        payslip_run_id = int(request.httprequest.cookies.get('payslip_run'))
        res = super().create(vals_list)
        for rec in res:
            if self._context.get('import_file') and payslip_run_id:
                payslip_id = self.env['hr.payslip'].search([('payslip_run_id', '=', payslip_run_id),('employee_id', '=', rec.th_employee.id)])
                rec.th_hr_payslip_id = payslip_id.id
                payslip_id.compute_sheet()
            rec.th_month = self.format_th_month(rec.th_month)
            if self._context.get('import_file') and rec.th_registration_number:
                rec.write({'th_employee': self.env['hr.employee'].search([('registration_number', '=', rec.th_registration_number)])})
        return res

    def write(self, vals):
        if vals.get('th_month'):
            vals['th_month'] = self.format_th_month(vals['th_month'])
        return super().write(vals)

    @api.depends('th_amount', 'th_qty')
    def compute_th_total(self):
        for rec in self:
            rec.th_total = rec.th_amount * rec.th_qty if rec.th_amount and rec.th_qty else 0.0
