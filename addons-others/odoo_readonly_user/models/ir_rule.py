# -*- coding: utf-8 -*-
from odoo import api, models
from odoo.osv import expression


class IrRule(models.Model):
    """Inherits the ir rule for restricting the user from accessing data."""
    _inherit = 'ir.rule'

    @api.model
    def _compute_domain(self, model_name, mode):
        """Overrides the domain method to allow only read access to the user."""
        res = super()._compute_domain(model_name, mode)
        model = ['res.users.log', 'res.users', 'mail.channel', 'mail.alias',
                 'bus.presence', 'res.lang',
                 'mail.channel.member']
        if self.env.user.has_group('odoo_readonly_user.group_users_readonly') \
                and mode in ('write', 'create', 'unlink') and\
                model_name not in model:
            return expression.AND([res, expression.FALSE_DOMAIN])
        return res
