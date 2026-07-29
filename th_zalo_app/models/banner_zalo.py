from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class BannerZalo(models.Model):
    _name = 'banner.zalo'
    _description = 'Banner Zalo'
    _rec_name = 'label'

    label = fields.Char(string='Label')
    thumbnail = fields.Char(string='Thumbnail URL')
    category_id = fields.Many2one('product.category', string='Category', ondelete='set null')

    @api.constrains("label", "thumbnail")
    def _th_validate_label(self):
        for rec in self:
            banner = self.sudo().search_read([('id', '!=', rec.id), ('label', '=', rec.label), ('thumbnail', '=', rec.thumbnail)], ['id'])
            if banner:
                raise ValidationError(_('Banner Zalo is already registered'))

    @api.model
    def create(self, values):
        res = super(BannerZalo, self).create(values)
        return res

    def write(self, values):
        res = super(BannerZalo, self).write(values)
        return res

    def delete_banner_by_id(self, record_id):
        record = self.browse(record_id)
        if not record.exists():
            raise ValidationError(_('Record not found'))
        record.unlink()
        return True
