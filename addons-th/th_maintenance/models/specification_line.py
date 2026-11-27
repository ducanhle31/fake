# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class EquipmentSpecifications(models.Model):
    _name = "th.specification.line"
    _description = 'Specification Line'
    _sql_constraints = [
        ('specification_type_line_uniq', 'unique (specification_type_id, equipment_id)', _('Duplicate specification type, please check and try again!'))
    ]

    name = fields.Char(string="Thông số")
    specification_type_id = fields.Many2one(comodel_name="th.specification.type",
                                                      string="Specification Type",
                                                      ondelete="restrict")
    equipment_id = fields.Many2one(comodel_name="maintenance.equipment", ondelete="cascade")
    th_asset_allocation = fields.Many2one(string="Cấp phát tài sản", comodel_name="th.asset.allocation", ondelete="cascade")
    value = fields.Char('Value')