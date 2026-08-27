from odoo import api, fields, models


class ThB2CResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_b2c_realtime_mode_all = fields.Boolean(
        string="Đồng bộ tất cả B2C theo realtime",
    )
    th_b2c_time_out = fields.Integer(
        string="Thời gian timeout API B2C (giây)",
        default=10,
    )

    def set_values(self):
        super().set_values()
        ICP = self.env['ir.config_parameter'].sudo()
        ICP.set_param('th.b2c.realtime.mode.all', self.th_b2c_realtime_mode_all)
        ICP.set_param('th.b2c.time.out', self.th_b2c_time_out)

    @api.model
    def get_values(self):
        res = super().get_values()
        ICP = self.env['ir.config_parameter'].sudo()
        res.update(
            th_b2c_realtime_mode_all=ICP.get_param('th.b2c.realtime.mode.all'),
            th_b2c_time_out=int(ICP.get_param('th.b2c.time.out')) if ICP.get_param('th.b2c.time.out') else 10,
        )
        return res
