from odoo import api, fields, models


class ThB2BResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_b2b_realtime_mode_all = fields.Boolean(
        string="Đồng bộ tất cả theo realtime",
    )
    th_time_out = fields.Integer(
        string="Thời gian timeout API (giây)",
        default=3,
    )

    def set_values(self):
        super().set_values()
        ICP = self.env['ir.config_parameter'].sudo()
        ICP.set_param('th.b2b.realtime.mode.all', self.th_b2b_realtime_mode_all)
        ICP.set_param('th.b2b.time.out', self.th_time_out)

    @api.model
    def get_values(self):
        res = super().get_values()
        ICP = self.env['ir.config_parameter'].sudo()
        res.update(
            th_b2b_realtime_mode_all=ICP.get_param('th.b2b.realtime.mode.all'),
            th_time_out=int(ICP.get_param('th.b2b.time.out')) if ICP.get_param('th.b2b.time.out') else 10,
        )
        return res
