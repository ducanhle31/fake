from odoo import models, fields
from .. import data


class AssetState(models.Model):
    _name = 'th.asset.state'
    _description = 'Trạng thái cấp phát tài sản'

    name = fields.Char(string="Tên trạng thái", required=True)
    th_sequence = fields.Integer(string="Thứ tự", default=10)

class SimAssetState(models.Model):
    _name = 'th.sim.state'
    _description = 'Trạng thái sim'

    # name = fields.Char(string="Tên trạng thái", required=True)
    # th_sim_states = fields.Selection(data.constants.SIM_STATES, string="Trạng thái SIM")

class EquipmentState(models.Model):
    _name = 'th.equipment.state'
    _description = 'Trạng thái tài sản'

    name = fields.Char(string="Tên trạng thái", required=True)
    th_equipment_states = fields.Selection(data.constants.EQUIPMENT_STATES, string="Trạng thái thiết bị")
