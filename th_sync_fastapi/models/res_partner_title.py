import logging
from odoo import api, fields
from odoo.models import BaseModel
from odoo.exceptions import UserError
from ..sync_helper_one_way import THSyncHelper

_logger = logging.getLogger(__name__)
class ThInfoChannel(BaseModel):
    _name = 'res.partner.title'
    _inherit = ["res.partner.title", "th.intermediate.table"]


    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'name': rec.name if rec.name else False,
            'shortcut': rec.shortcut if rec.shortcut else False,
        }
        data_send = {
             'name': rec.name if rec.name else False,
            'shortcut': rec.shortcut if rec.shortcut else False,
        } if is_mapping else None

        return data, data_send


    @api.model
    def th_create_or_update_res_partner_title(self, loyalty_data=None):
        _logger.info(f"Create_or_Write Trigger for res partner title: {loyalty_data.id}")
        for rec in loyalty_data:
            th_data, th_data_send = self.get_data_sync(rec)
            val = {
                'name': rec.name,
                'th_type_sync': 'ontime',
                'th_internal_id': rec.id,
                'th_data': th_data,
                'th_data_send': th_data_send,
                'th_system': 'b2b',
            }
            self.sudo().th_func_create_or_update(val)

    # @api.model
    # def th_delete_channel(self, channel_data=None):
    #     _logger.info(f"Delete Trigger for channel: {channel_data.id}")
    #     for rec in channel_data:
    #         th_data, _ = self.get_data_sync(rec)
    #         val = {
    #             'name': rec.name,
    #             'th_type_sync': 'ontime',
    #             'th_internal_id': rec.id,
    #             'th_data': th_data,
    #             'th_system': 'b2b',
    #         }
    #         new = self.sudo().th_func_delete(val)