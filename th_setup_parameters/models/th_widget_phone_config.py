from odoo import models, fields, api


class WidgetPhoneConfig(models.Model):
    _name = 'th.widget.phone.config'
    _description = 'Config to show Phone widget by model'
    _rec_name = 'th_model_name'

    th_model_id = fields.Many2one('ir.model', string='Model', required=True, ondelete='cascade')
    th_model_name = fields.Char(related='th_model_id.model', store=True, readonly=True)
