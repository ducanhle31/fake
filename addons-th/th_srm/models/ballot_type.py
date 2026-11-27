from odoo import models, fields, _


class BallotType(models.Model):
    _name = "th.ballot.type"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Loại phiếu"

    name = fields.Char('Loại phiếu', required=True)
    th_ballot_status_ids = fields.One2many('th.ballot.status', 'th_ballot_type_id', string='Trạng thái phiếu học tập')


class BallotStatus(models.Model):
    _name = "th.ballot.status"
    _description = "Trạng thái phiếu học tập"

    name = fields.Char(string="Trạng thái", required=True)
    th_ballot_type_id = fields.Many2one('th.ballot.type', string="Loại phiếu")
