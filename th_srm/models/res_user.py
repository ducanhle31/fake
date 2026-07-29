from odoo import fields, models, api


class ResUsers(models.Model):
    _inherit = "res.users"

    th_manager_of_user_ids = fields.Many2many(comodel_name="res.users", relation="th_srm_leader_ref",
                                              column1="th_srm_user", column2="th_srm_leader", string="Đội trưởng",
                                              store=True)
