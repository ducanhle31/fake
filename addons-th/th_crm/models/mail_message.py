from odoo import api, fields, models

class MailMessage(models.Model):
    _inherit = 'mail.message'
    success = fields.Boolean()
    crm_lead_id = fields.Many2one('crm.lead', string="Cơ hội")

    # @api.model_create_multi
    # def create(self, vals_list):
    #     res = super().create(vals_list)
    #     for message in res:
    #         if not message['success'] and message['model'] == 'th.student.profile' and message['message_type'] == 'comment':
    #             lead_ids = self.env['crm.lead'].search([('th_student_profile_id', '=', message['res_id'])])
    #             student_profile = self.env['th.student.profile'].search([('id', '=', message['res_id'])])
    #             if lead_ids:
    #                 for lead_id in lead_ids:
    #                     self.env['mail.message'].create({
    #                         'body': message['body'],
    #                         'res_id': lead_id.id,
    #                         'attachment_ids': [(6, 0, message['attachment_ids'].ids)],
    #                         'model': 'crm.lead',
    #                         'message_type': 'comment',
    #                         'author_id': self.env.user.partner_id.id,
    #                         'success': True
    #                     })
    #                 # lead_id.th_last_check = fields.Date.today()
    #             if student_profile:
    #                 student_profile.th_last_check = fields.Date.today()
    #         if not message['success'] and message['model'] == 'crm.lead' and message['message_type'] == 'comment':
    #             profile_ids = self.env['th.student.profile'].search([('th_lead_id', '=', message['res_id'])])
    #             if profile_ids:
    #                 for profile in profile_ids:
    #                     self.env['mail.message'].sudo().create({
    #                         'body': message['body'],
    #                         'res_id': profile.id,
    #                         'model': 'th.student.profile',
    #                         'attachment_ids': [(6, 0, message['attachment_ids'].ids)],
    #                         'message_type': 'comment',
    #                         'author_id': self.env.user.partner_id.id,
    #                         'success': True
    #                     })

    #     return res