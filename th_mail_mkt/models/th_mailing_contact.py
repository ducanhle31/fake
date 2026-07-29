import re
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ThMailingContact(models.Model):
    _inherit = 'mailing.contact'

    @api.constrains('email')
    def _th_check_email_format(self):
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        for rec in self:
            if not rec.email:
                raise ValidationError(_("Email là trường bắt buộc không được để trống."))
            if rec.email and not re.match(email_regex, rec.email):
                raise ValidationError(_("Email '%s' không đúng định dạng.") % rec.email)
