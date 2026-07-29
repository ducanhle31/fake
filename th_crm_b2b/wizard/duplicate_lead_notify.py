import xmlrpc

from odoo import fields, models, api, _
from markupsafe import Markup
from datetime import date
from datetime import datetime

from odoo.exceptions import ValidationError


class DuplicateLeadNotifyB2b(models.TransientModel):
    _name = 'th.duplicate.lead.notify.wr.b2b'
    _description = 'Duplicate Lead Notifications'

    new_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội khiếu nại")
    th_description = fields.Text(string="Mô tả")

    # gửi khiếu nại b2b
    def th_send_noti_b2b(self):
        self.ensure_one()
        lead_id = self.env['crm.lead']
        # lấy bản ghi trùng cũ nhất k phải L8
        lead_id_f = self.env['crm.lead'].sudo().search(
            [('partner_id', '=', self.new_lead_id.partner_id.id), ('th_is_a_duplicate_opportunity', '=', False),
             ('th_origin_id', '=', self.new_lead_id.th_origin_id.id)]).filtered(
            lambda d: not d.stage_id.is_won and not d.th_is_close_lead)
        if lead_id_f:
            lead_id = lead_id_f[-1]
        new_lead_id = self.new_lead_id
        des = lead_id.th_duplicate_description
        if des:
            des = Markup(lead_id.th_duplicate_description + "\n" + " Cơ hội " + self.new_lead_id.name + " của " + self.create_uid.name + " Yêu cầu check trùng với mô tả:\n" + self.th_description)
        else:
            des = Markup("Cơ hội" + self.new_lead_id.name + " của " + self.create_uid.name + " Yêu cầu check trùng với mô tả:\n" + self.th_description)
        lead_id.sudo().with_context(crm_create=True).write({'th_duplicate_description': Markup(des),
                                                            'th_duplicate_date': fields.Date.today(),
                                                            'th_duplicate_type': 'need_handle'})
        # new_lead_id.sudo().write({'th_duplicate_date': fields.Date.today(),
        #                           'th_duplicate_type': 'need_handle'
        #                           })
        self.env['th.duplicate.check.history'].search([('th_lead_samp_id_old', '=', new_lead_id.id), ('th_lead_samp_id_new', '=', lead_id.id)], limit=1).write({'th_duplicate_type': 'need_handle'})
