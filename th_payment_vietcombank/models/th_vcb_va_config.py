from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

from ..utils.va_number import DEFAULT_VA_CODE, DEFAULT_VA_PREFIX, VA_CODE_SIZE, create_va_number


class ThVcbVaConfig(models.Model):
    _name = 'th.vcb.va.config'
    _description = 'VCB VA Code Configuration by Origin'
    _rec_name = 'th_va_code'

    th_origin_id = fields.Many2one(
        comodel_name='th.origin',
        string='Trường',
        required=True,
        ondelete='cascade',
    )
    th_va_code = fields.Char(
        string='Mã VA',
        required=True,
        default=DEFAULT_VA_CODE,
        help='Mã trường trong MID/VA number của Vietcombank, ví dụ A01, A02.',
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        (
            'th_origin_id_unique',
            'unique(th_origin_id)',
            'Mỗi trường chỉ được cấu hình một mã VA Vietcombank.',
        ),
        (
            'th_va_code_unique',
            'unique(th_va_code)',
            'Mã VA Vietcombank đã được dùng cho trường khác.',
        ),
    ]

    @api.model
    def _get_va_prefix(self):
        return self.env['ir.config_parameter'].sudo().get_param(
            'th_payment_vietcombank.va_prefix',
            default=DEFAULT_VA_PREFIX,
        ) or DEFAULT_VA_PREFIX

    def name_get(self):
        result = []
        for record in self:
            name = "%s - %s" % (record.th_origin_id.display_name, record.th_va_code)
            result.append((record.id, name))
        return result

    @api.model
    def _normalize_va_code(self, va_code):
        return (va_code or '').strip().upper()

    @api.constrains('th_va_code')
    def _check_th_va_code(self):
        for record in self:
            va_code = record._normalize_va_code(record.th_va_code)
            if len(va_code) != VA_CODE_SIZE or not va_code.isalnum():
                raise ValidationError(
                    _("Mã VA Vietcombank phải gồm đúng %s ký tự chữ/số.") % VA_CODE_SIZE
                )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('th_va_code'):
                vals['th_va_code'] = self._normalize_va_code(vals['th_va_code'])
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('th_va_code'):
            vals['th_va_code'] = self._normalize_va_code(vals['th_va_code'])
        return super().write(vals)

    @api.model
    def _get_va_code_by_origin(self, origin):
        origin_id = origin.id if origin else False
        config = self.sudo().search([
            ('th_origin_id', '=', origin_id),
            ('active', '=', True),
        ], limit=1)

        return config.th_va_code or DEFAULT_VA_CODE

    @api.model
    def create_va_number_for_invoice(self, invoice):
        invoice.ensure_one()
        va_code = self._get_va_code_by_origin(invoice.th_srm_major)

        return create_va_number(
            invoice.th_reference_invoice,
            va_code=va_code,
            va_prefix=self._get_va_prefix(),
        )
