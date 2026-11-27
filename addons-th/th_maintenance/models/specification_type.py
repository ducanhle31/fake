# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class EquipmentSpecificationType(models.Model):
    _name = 'th.specification.type'
    _description = 'Specification Type'
    _order = 'name'
    _inherit = ['mail.thread']

    _sql_constraints = [
        (
            'unique_name',
            'unique(name)',
            'Tên loại thông số kỹ thuật không được trùng.'
        )
    ]

    name = fields.Char('Name', translate=True, tracking=True)
    active = fields.Boolean('Active', default=True, tracking=True)
    description = fields.Text('Description')

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            name = (rec.name or '').strip()
            if not name:
                raise ValidationError(_("Tên không được để trống."))

            domain = [
                ('id', '!=', rec.id),
                ('name', '=ilike', name),
            ]
            if self.search_count(domain):
                raise ValidationError(_("Tên loại thông số kỹ thuật không được trùng."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = vals.get('name', '').title()
        return super().create(vals_list)

    def copy(self, default=None):
        self.ensure_one()
        default = dict(default or {}, name=_('%s (copy)', self.name))
        return super(EquipmentSpecificationType, self).copy(default)


class SpecificationPrivateType(models.Model):
    _name = 'th.specification.private.type'
    _description = 'Specification Private Type'
    _order = 'name'
    _inherit = ['mail.thread']

    name = fields.Char('Name', translate=True, tracking=True)
    active = fields.Boolean('Active', default=True, tracking=True)
    description = fields.Text('Description')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = vals.get('name', '').title()
        return super().create(vals_list)

    def copy(self, default=None):
        self.ensure_one()
        default = dict(default or {}, name=_('%s (copy)', self.name))
        return super(SpecificationPrivateType, self).copy(default)

        