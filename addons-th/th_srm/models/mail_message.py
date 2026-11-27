from odoo import api, fields, models
from lxml import html

class MailMessage(models.Model):
    _inherit = 'mail.message'

    th_student_display_url = fields.Char(string="Sinh viên", compute="_compute_th_student_display_url", store=False)
    short_description = fields.Char(string="Mô tả ngắn", compute="_compute_short_description", store=False)

    def create(self, vals_list):
        res = super().create(vals_list)
        for message in res:
            if message['model'] == 'th.tuition.ticket' and message['message_type'] == 'comment':
                student = self.env['th.student'].sudo().search([('th_tuition_care_ids', '=', message['res_id'])])
                tuition_ticket = self.env['th.tuition.ticket'].sudo().search([('id', '=', message['res_id'])])
                if student:
                    self.env['mail.message'].sudo().create({
                        'body': message['body'],
                        'res_id': student.id,
                        'model': 'th.student',
                        'message_type': 'comment',
                        'author_id': self.env.user.partner_id.id,
                    })
                    tuition_ticket.th_last_check = fields.Date.today()
                    student.th_last_check = fields.Date.today()
            if message['model'] == 'th.learning.ticket' and message['message_type'] == 'comment':
                student = self.env['th.student'].sudo().search([('th_learning_care_ids', '=', message['res_id'])])
                learning_ticket = self.env['th.learning.ticket'].sudo().search([('id', '=', message['res_id'])])
                if student:
                    self.env['mail.message'].sudo().create({
                        'body': message['body'],
                        'res_id': student.id,
                        'model': 'th.student',
                        'message_type': 'comment',
                        'author_id': self.env.user.partner_id.id,
                    })
                    learning_ticket.th_last_check = fields.Date.today()
                    student.th_last_check = fields.Date.today()
        return res

    @api.depends('res_id', 'model')
    def _compute_th_student_display_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        for record in self:
            if record.model == 'th.student' and record.res_id:
                student = self.env['th.student'].sudo().browse(record.res_id)
                if student.exists():
                    name = student.display_name
                    url = f"{base_url}/web#id={student.id}&model=th.student&view_type=form"
                    record.th_student_display_url = f'<a href="{url}" target="_blank">{name}</a>'
                else:
                    record.th_student_display_url = ''
            else:
                record.th_student_display_url = ''

    @api.depends('body')
    def _compute_short_description(self):
        for record in self:
            body = html.fromstring(record.body).text_content() if record.body else ''
            record.short_description = (body[:50] + '...') if len(body) > 50 else body