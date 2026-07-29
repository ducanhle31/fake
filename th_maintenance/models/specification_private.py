# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class EquipmentSpecifications(models.Model):
    _name = "th.specification.private"
    _description = 'Thông tin riêng'
    _sql_constraints = [
        ('specification_private_uniq', 'unique (specification_type_id, equipment_id)', _('Duplicate specification type, please check and try again!'))
    ]

    specification_type_id = fields.Many2one(comodel_name="th.specification.private.type",
                                            string="Loại thông số",
                                            domain="[('id', 'in', th_equipment_spec_private_ids)]",
                                            ondelete="restrict", required=True)
    equipment_id = fields.Many2one(comodel_name="maintenance.equipment", ondelete="cascade")
    th_equipment_spec_private_ids = fields.Many2many(
        'th.specification.private.type',
        compute='_compute_equipment_spec_ids',
        store=False
    )
    value = fields.Char('Giá trị', required=True)

    @api.depends('equipment_id')
    def _compute_equipment_spec_ids(self):
        for rec in self:
            rec.th_equipment_spec_private_ids = rec.equipment_id.category_id.th_specification_private_ids
