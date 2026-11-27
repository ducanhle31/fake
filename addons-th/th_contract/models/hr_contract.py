from odoo import models, fields, api, _, exceptions
from datetime import date, timedelta
from odoo.http import request


class HrContract(models.Model):
    _inherit = 'hr.contract'

    name = fields.Char('Contract Name')
    th_factor = fields.Float("Coefficients salary", default=1, tracking=True)
    pit_withheld = fields.Integer('Amount of PIT withheld')
    deduction_family_circumstances = fields.Integer('Total deduction for family circumstances')
    number_of_dependant = fields.Integer('Number of dependant')
    charitable_deducted = fields.Integer('Charitable, humanitarian, education promotion deduction')
    superannuation_deducted = fields.Integer('Tax-deductible superannuation contributions')
    hr_responsible_id = fields.Many2one(default=lambda self: self.env.user.id)

    @api.constrains('state')
    def check_state(self):
        for rec in self:
            if rec.state and rec.state == 'open':
                check_running = self.env['hr.contract'].search([('employee_id', '=', self.employee_id.id), ('state', '=', 'open'), ('id', '!=', rec.id)])
                if check_running:
                    raise exceptions.ValidationError(_("This employee already has a running contract, make sure an employee has only one running contract."))
                if rec.date_end and rec.date_end < fields.Date.today():
                    raise exceptions.ValidationError(_("Ended contract cannot change running status."))

    @api.onchange('th_factor', 'wage', 'deduction_family_circumstances', 'number_of_dependant', 'insurance_is_deducted')
    def _check_fields(self):
        # th_factor
        if self.th_factor < 0 or self.th_factor > 1:
            raise exceptions.ValidationError(_('Coefficients salary must be between 0 and 100'))
        # wage
        if self.wage < 0:
            raise exceptions.ValidationError(_('Wage cannot be negative'))
        # number_of_dependant
        if self.number_of_dependant < 0:
            raise exceptions.ValidationError(_('Number of dependant cannot be negative'))
        # deduction_family_circumstances
        if self.deduction_family_circumstances < 0:
            raise exceptions.ValidationError(_('Total deduction for family circumstances cannot be negative'))
        # insurance_is_deducted
        if self.insurance_is_deducted < 0:
            raise exceptions.ValidationError(_('Insurance amount is deducted cannot be negative'))

    # def _assign_open_contract(self):
    #     for contract in self:
    #         contract.employee_id.sudo().write({'contract_id': contract.id, 'th_state': 'official_staff' if self.contract_type_id and self.contract_type_id.code == 'OC' else 'probationary'})

    def _cron_remind_manager_expired_contract(self):
        try:
            th_contract_reminder_delay = int(self.env['ir.config_parameter'].sudo().get_param('th_contract_reminder_delay', default=False))
            expired_date = date.today() + timedelta(days=th_contract_reminder_delay)
            contracts = self.env['hr.contract'].sudo().search([('state', '=', 'open'), ('date_end', '!=', False)])
            expired_contracts = contracts.filtered(lambda l: l.date_end == expired_date)
            for contract in expired_contracts:
                contract.with_context().send_remind_email_contract_expired_to_manager()
        except Exception as e:
            raise exceptions.ValidationError(_('Unknown error when run this scheduled action, try again!'))


    def send_remind_email_contract_expired_to_manager(self):
        template_id = self.env.ref('th_contract.th_contract_expired_remind_template').id
        template = self.env['mail.template'].browse(template_id)
        ctx = {
            'url': self.get_contract_url()
        }
        template.with_context(ctx).send_mail(self.id, force_send=True)


    def get_contract_url(self):
        url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
        url += '/web?db=%s#id=%s&view_type=form&model=hr.contract' % (request.env.cr.dbname, self.id)
        return url

    def action_open_import_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Import records'),
            'res_model': 'import.contract.wizard',
            'view_mode': 'form',
            'target': 'new',
        }