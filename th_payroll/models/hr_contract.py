from odoo import models, fields, api
from datetime import timedelta


class HrContract(models.Model):
    _inherit = 'hr.contract'

    th_salary_history_ids = fields.One2many(
        'th.salary.history',
        'th_contract_id',
        string='Lịch sử lương'
    )

    def _th_create_salary_history_on_change(self, changed_fields):
        """
        Method để tự động tạo bản ghi lịch sử lương khi các trường quan trọng thay đổi.
        Các trường được theo dõi: job_id, department_id, wage, th_responsibility_allowance, th_social_insurance_salary
        """
        for contract in self:
            if contract.employee_id:
                # Fields to track for salary history
                tracked_fields = {
                    'job_id',
                    'department_id',
                    'wage',
                    'th_responsibility_allowance',
                    'th_social_insurance_salary'
                }

                # Check if any tracked field has changed
                if not any(field in changed_fields for field in tracked_fields):
                    return

                # Get current salary history for this employee
                current_history = self.env['th.salary.history'].search([
                    ('th_contract_id', '=', contract.id),
                    ('th_end_date', '=', False)
                ], limit=1, order='th_effective_date desc')

                # Prepare data for new history record
                new_history_data = {
                    'th_contract_id': contract.id,
                    'th_job_id': contract.job_id.id if contract.job_id else False,
                    'th_department_id': contract.department_id.id if contract.department_id else False,
                    'th_basic_wage': contract.wage or 0,
                    'th_responsibility_allowance': contract.th_responsibility_allowance or 0,
                    'th_social_insurance_salary': contract.th_social_insurance_salary or 0,
                    'th_effective_date': fields.Date.today(),
                    'th_currency_id': self.env.company.currency_id.id,
                    'th_state': 'active'
                }

                # Check if new values are different from current history
                if current_history:
                    is_different = False
                    for field in tracked_fields:
                        if field == 'job_id':
                            if (current_history.th_job_id.id if current_history.th_job_id else None) != (
                                    contract.job_id.id if contract.job_id else None):
                                is_different = True
                                break
                        elif field == 'department_id':
                            if (current_history.th_department_id.id if current_history.th_department_id else None) != (
                                    contract.employee_id.department_id.id if contract.employee_id.department_id else None):
                                is_different = True
                                break
                        elif field == 'wage':
                            if current_history.th_basic_wage != (contract.wage or 0):
                                is_different = True
                                break
                        elif field == 'th_responsibility_allowance':
                            if current_history.th_responsibility_allowance != (
                                    contract.th_responsibility_allowance or 0):
                                is_different = True
                                break
                        elif field == 'th_social_insurance_salary':
                            if current_history.th_social_insurance_salary != (contract.th_social_insurance_salary or 0):
                                is_different = True
                                break

                    if is_different:
                        # Create new history record
                        new_history = self.env['th.salary.history'].create(new_history_data)

                        # Update end_date of previous history to one day before
                        effective_date = new_history.th_effective_date
                        end_date = effective_date - timedelta(days=1)
                        current_history.write({'th_end_date': end_date, 'th_state': 'expired'})
                else:
                    # No existing history, create new one
                    self.env['th.salary.history'].create(new_history_data)

    def write(self, values):
        """Override write to track changes and create salary history"""
        result = super(HrContract, self).write(values)

        # Track changes and create history
        self._th_create_salary_history_on_change(values.keys())

        return result

    def th_action_view_salary_history(self):
        """
        Action để mở form lịch sử lương của hợp đồng
        """
        self.ensure_one()

        return {
            'name': 'Lịch sử lương',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.contract',
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(self.env.ref('th_payroll.th_contract_form_view_salary_history').id, 'form')],
            'target': 'current'
        }
