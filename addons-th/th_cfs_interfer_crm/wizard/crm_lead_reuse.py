import logging

from markupsafe import Markup
import json

from odoo.addons.queue_job.delay import group, chain
from odoo import fields, models, api, _
from odoo.tools.safe_eval import safe_eval
from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)


class LeadReuse(models.TransientModel):
    _inherit = "crm.lead.reuse"

    # Tái sử dụng cơ hội
    def open_lead(self):
        res = super(LeadReuse, self).open_lead()
        active_ids = self.env['crm.lead'].browse(self._context.get('active_ids'))
        # tái kho lên cskh
        if not self._context.get('action_assign'):
            lead_crm = []
            for i in range(0, len(active_ids.ids), 100):
                lead_crm.append(active_ids[i:i + 100])
            for datas in lead_crm:
                value_reuse = {'name_reuse': self.name,
                               'ring_id': self.th_dividing_ring_id.id if self.th_dividing_ring_id else False,
                               'id_origin': self.th_origin_id.id,
                               'th_type': self.th_select_type,
                               'th_source_code_css': self.th_source_code_css,
                               'user_reuse_id': self.th_user_ids.ids,
                               'th_status_group_id':self.th_status_group_id,
                               'th_status_detail_id':self.th_status_detail_id,
                               }
                # self.env['crm.lead'].sudo().with_delay().th_create_ccs_lead(datas,value_reuse)
                group_divide_action = (self.env['crm.lead'].sudo().delayable().with_delay().th_create_ccs_lead(datas,value_reuse))
                group_done = (self.delayable().th_finish_divide_lead(datas))
                chain(group_divide_action, group_done).delay()
            msg = ("Cơ hội đang được tái sử dụng, vui lòng đợi ít phút rồi f5 và không thao tác nữa!")
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                "simple_notification",
                {
                    "title": "Warning",
                    "message": msg,
                    'sticky': True,
                    "warning": False
                }
            )
        return res

    # tạo mới cơ hội crm.lead từ ccs.lead
    def th_create_and_divide_lead(self):
        if self._context.get('crm_form_id'):
            ccs_lead_ids = self.env['ccs.lead'].browse(self._context.get('crm_form_id'))
            self.index = 0
            for rec in ccs_lead_ids:
                if self.th_select_type == 'ring':
                    new_lead = rec.action_create_crm_lead()
                    user = self.th_dividing_ring_id.action_assign_leads_dividing_ring()
                    new_lead.sudo().write({'user_id': user,
                                           'th_dividing_ring_id': self.th_dividing_ring_id.id})
                elif self.th_select_type == 'user':
                    th_user_ids = self.th_user_ids.ids
                    new_lead = rec.action_create_crm_lead()
                    new_lead.sudo().write({'user_id': th_user_ids[self.index]})
                    self.index = (self.index + 1) % len(th_user_ids)
                else:
                    new_lead = rec.action_create_crm_lead()
                    new_lead.sudo().write({'user_id': self.env.uid})
            return {
                'type': 'ir.actions.client',
                'tag': 'reload',
            }
        # tạo từ list view cskh
        else:
            lead_crm = []
            ccs_lead_ids = self.env['ccs.lead'].browse(self._context.get('active_ids'))
            if self.th_check_waiting_lead_qty > 0:
                raise UserError(
                    "Cơ hội đang trong hàng đợi, vui lòng không thao tác thêm nữa!")
            ccs_lead_ids.sudo().write({'th_check_waiting_lead': True})
            for i in range(0, len(ccs_lead_ids.ids), 100):
                lead_crm.append(ccs_lead_ids[i:i + 100])
            for data in lead_crm:
                group_divide_action = (self.sudo().delayable().with_delay().th_create_lead(data))
                group_done = (self.delayable().th_finish_divide_lead(data))
                chain(group_divide_action, group_done).delay()
            msg = ("Cơ hội đang được tạo mới, vui lòng đợi ít phút và không thao tác nữa!")
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                "simple_notification",
                {
                    "title": "Warning",
                    "message": msg,
                    'sticky': True,
                    "warning": False
                }
            )

    # tạo mới cơ hội
    def th_create_lead(self, data):
        try:
            if self.th_select_type == 'ring':
                for rec in data:
                    new_lead = rec.action_create_crm_lead()
                    user = self.th_dividing_ring_id.action_assign_leads_dividing_ring()
                    new_lead.sudo().write({'user_id': user,
                                           'th_dividing_ring_id': self.th_dividing_ring_id.id})
            elif self.th_select_type == 'user':
                th_user_ids = self.th_user_ids.ids
                for rec in data:
                    new_lead = rec.action_create_crm_lead()
                    new_lead.sudo().write({'user_id': th_user_ids[self.index]})
                    self.index = (self.index + 1) % len(th_user_ids)
            else:
                for rec in data:
                    new_lead = rec.action_create_crm_lead()
                    new_lead.sudo().write({'user_id': self.env.uid})
        except Exception as e:
            _logger.exception('%s', e)  # Ghi log lỗi
            return {"error": e}

    def th_finish_divide_lead(self, records=None):
        msg = ("Tiến trình đã hoàn thành")
        if records:
            records.sudo().write({'th_check_waiting_lead': False})
            msg = ("Tiến trình đã hoàn thành! %s bản ghi" % len(records))
        self.env['bus.bus']._sendone(
            self.env.user.partner_id,
            "simple_notification",
            {
                "title": "Hoàn tất",
                "message": msg,
                'sticky': True,
                "type": 'success'
            }
        )