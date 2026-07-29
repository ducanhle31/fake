from odoo import models, fields, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    def popup_view_setting_queue(self):
        return {
            'name': _('Queue Config'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.queue.setting',
            'view_mode': 'tree,form',
            'views': [
                (self.env.ref('th_message_queue.view_queue_config_list').id, 'tree'),
                (self.env.ref('th_message_queue.view_queue_config_form').id, 'form')
            ],
            'target': 'main',
            'context': {},
        }