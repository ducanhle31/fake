# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
import ast


class HrAppraisalsRun(models.Model):
    _name = 'hr.appraisal.run'
    _description = "Chạy đánh giá"

    name = fields.Char("Name", required=True)
    rule_employee_domain = fields.Char("Employee domain")
    dead_line = fields.Date("Deadline", required=True)
    state = fields.Selection([('draft', 'Draft'), ('new', 'New'),
                              ('pending', 'Pending'), ('done', 'Done'),
                              ('cancel', 'Cancel')], default='draft')
    appraisal_ids = fields.One2many('hr.appraisal', 'hr_appraisal_run_id')
    appraisal_count = fields.Integer("Appraisal count", compute='_compute_appraisal_count')
    hr_appraisal_type_id = fields.Many2one('hr.appraisal.type', string='Appraisal type', required=True, ondelete='restrict')

    def action_generate_appraisal(self):
        self._generate_appraisal()
        self.state = 'new'

    def action_confirm(self):
        for appraisal in self.appraisal_ids:
            appraisal.action_confirm()
        self.state = 'pending'

    def action_done(self):
        for appraisal in self.appraisal_ids:
            appraisal.action_done()
        self.state = 'done'

    def action_cancel(self):
        for appraisal in self.appraisal_ids:
            appraisal.action_cancel()
        self.state = 'cancel'

    def _generate_appraisal(self):
        self = self.sudo()
        appraisal = self.env['hr.appraisal']
        employee_domain = ast.literal_eval(self.rule_employee_domain or "[]")
        employee_ids = self.env['hr.employee'].search(employee_domain)
        for employee in employee_ids:
            manager_ids = []
            direct_manager = employee.parent_id.id
            indirect_manager = employee.parent_id.parent_id.id
            direct_manager and manager_ids.append(direct_manager)
            indirect_manager and manager_ids.append(indirect_manager)
            appraisal.create({
                'employee_id': employee.id,
                'manager_ids': [(6, 0, manager_ids)],
                'date_close': self.dead_line,
                'hr_appraisal_type_id': self.hr_appraisal_type_id.id,
                'hr_appraisal_run_id': self.id
            })

    @api.depends('appraisal_ids')
    def _compute_appraisal_count(self):
        for rec in self:
            rec.appraisal_count = len(rec.appraisal_ids)

    def action_open_appraisal(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Appraisals'),
            'view_mode': 'kanban,tree,form',
            'res_model': 'hr.appraisal',
            'domain': [('hr_appraisal_run_id', '=', self.id)],
        }



