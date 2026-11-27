from odoo import api, fields
from odoo.models import BaseModel


class Partner(BaseModel):
    _inherit = 'th.student'

    @api.model
    def th_get_student(self, item_id=None):
        return self.sudo().search([('th_student_code', '=', item_id)], limit=1)
