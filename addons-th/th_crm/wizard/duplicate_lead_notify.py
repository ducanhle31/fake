import logging

from uuid import uuid4

from odoo import fields, models, api, _
from markupsafe import Markup
from datetime import date
from datetime import datetime

from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class DuplicateLeadNotify(models.TransientModel):
    _name = 'th.duplicate.lead.notify.wr'
    _description = 'Duplicate Lead Notifications'

    new_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội báo trùng")
    th_description = fields.Text(string="Mô tả")
    active = fields.Boolean('Active', default=True)
    th_uuid = fields.Char(string="UUID", copy=False, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Sinh UUID cho bản ghi mới nếu chưa có
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
        return super().create(vals_list)

    def th_send_noti(self):
        self.ensure_one()
        lead_id = self.env['crm.lead'].sudo().search(
                        [('id', '!=', self.new_lead_id.id), ('th_origin_id', '=', self.new_lead_id.th_origin_id.id),
                         ('partner_id', '=', self.new_lead_id.partner_id.id), ('th_is_a_duplicate_opportunity', '=', False)])
        if len(lead_id) > 1:
            lead_id = lead_id.filtered(lambda l: not l.th_is_close_lead)[:1]
            if not lead_id:
                lead_id = lead_id[:1]
        new_lead_id = self.new_lead_id.with_context(crm_create=True)
        self.new_lead_id.with_context(crm_create=True).sudo().th_user_complaints = self.env.uid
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

        msg = ("Đã gửi yêu cầu khiếu nại thành công!")
        self.env['bus.bus']._sendone(
            self.env.user.partner_id,
            "simple_notification",
            {
                "title": "Thành công",
                "message": msg,
                'sticky': True,
                "warning": False
            }
        )
        new_lead_id.sudo().with_context(crm_create=True).message_post(body=msg)

    def th_send_notif_aff(self, data=None):
        try:
            if not data:
                return False
            else:
                new_lead_id = self.env['crm.lead'].sudo().search([('id', '=', data.get('new_lead_id', False))])
                if not new_lead_id:
                    return False
                lead_id = self.env['crm.lead'].sudo().search(
                    [('partner_id', '=', new_lead_id.partner_id.id), ('th_is_a_duplicate_opportunity', '=', False),
                     ('th_origin_id', '=', new_lead_id.th_origin_id.id)], limit=1, order='id asc')
                des = lead_id.th_duplicate_description
                if des:
                    des = Markup(str(lead_id.th_duplicate_description) + "\n\n" + "Cơ hội " + str(new_lead_id.name) + " của " +
                                 data.get('create_uid_name', False) + " Yêu cầu check trùng với mô tả:\n " +
                                 data.get('th_description', False))
                else:
                    des = Markup("Cơ hội " + str(new_lead_id.name) + " của " + data.get('create_uid_name', False) +
                                 " Yêu cầu check trùng với mô tả:\n " + data.get('th_description', False))

            lead_id.sudo().write({'th_duplicate_description': Markup(des),
                                  'th_duplicate_date': fields.Date.today(),
                                  'th_duplicate_type': 'need_handle'})
            # new_lead_id.sudo().write({'th_duplicate_date': fields.Date.today(),
            #                           'th_duplicate_type': 'need_handle',})
            self.env['th.duplicate.check.history'].search([('th_lead_samp_id_old', '=', lead_id.id), ('th_lead_samp_id_new', '=', new_lead_id.id)],
                limit=1).write({'th_duplicate_type': 'need_handle'})

            return True
        except Exception as e:
            _logger.exception('%s', e)
            raise ValidationError(e)
