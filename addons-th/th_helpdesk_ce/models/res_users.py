from odoo import fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    th_manager_of_user_ids = fields.Many2many(
        "res.users",
        relation="th_helpdesk_leader_ref",
        column1="th_helpdesk_user_id",
        column2="th_helpdesk_leader_id",
        string="Đội trưởng",
        store=True,
    )
