from odoo import fields, models, api




class MailMessage(models.Model):
    _inherit = "mail.message"


    def th_create_mail_message(self, datas):
        mailmessage = super(MailMessage, self).create(datas)
        return mailmessage
