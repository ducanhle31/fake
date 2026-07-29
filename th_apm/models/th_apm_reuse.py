from odoo import fields, models, api, exceptions


class ThApmReuse(models.Model):
    _name = "th.apm.reuse"
    _description = "Cấu hình tái sử dụng"
    _order = "th_code"
    _rec_name = "th_code"

    th_code = fields.Char(string="Mã TSD")
    th_description = fields.Text(string="Mô tả")

    # check không cho trùng mã
    @api.constrains('th_code')
    def _check_unique_code(self):
        for rec in self:
            if self.search_count([('th_code', '=', rec.th_code), ('id', '!=', rec.id)]):
                raise exceptions.ValidationError("Mã tái sử dụng phải là duy nhất.")


class ThApmReuseHistory(models.Model):
    _name = "th.apm.reuse.history"
    _description = "Lịch sử tái sử dụng"
    _order = "th_reuse_date desc"

    th_apm_id = fields.Many2one('th.apm', string='Cơ hội', ondelete='cascade')
    th_reuse_count = fields.Integer(string="Lần tái")
    th_reuse_code = fields.Char(string="Mã TSD")
    th_reuse_date = fields.Date(string="Ngày TSD", default=fields.Date.today)
