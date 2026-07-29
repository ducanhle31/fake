from odoo import fields, models


class HelpdeskTicketReport(models.Model):
    _inherit = 'helpdesk.ticket.report.analysis'

    x_ticket_rating = fields.Selection([('1', 'Excellent'),
                                        ('2', 'Very good'),
                                        ('3', 'Good'),
                                        ('4', 'Satisfactory'),
                                        ('5', 'Not Satisfied')], string='Satisfied rating')
    th_in_progress_hours = fields.Integer(string="Execution time (hours)")
    th_sla_deadline = fields.Datetime("SLA Deadline",)

    def _select(self):
        select_str = super()._select()
        select_str += ", T.x_ticket_rating as x_ticket_rating, T.th_in_progress_hours as th_in_progress_hours, T.th_sla_deadline as th_sla_deadline"
        return select_str
