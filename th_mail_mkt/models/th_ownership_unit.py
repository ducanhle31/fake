from odoo import api, fields, models, _


class ThOwnershipUnit(models.Model):
    _inherit = 'th.ownership.unit'


    def th_list_mailing_view_action(self):
        """
        Trả về một action để mở Kanban view của mailing.list,
        lọc theo đơn vị sở hữu hiện tại.
        """
        self.ensure_one()
        # Lấy action window gốc
        action = self.env['ir.actions.act_window']._for_xml_id('mass_mailing.action_view_mass_mailing_lists')

        # Tùy chỉnh domain và context
        action['domain'] = [('th_ownership_unit_id', '=', self.id)]
        action['context'] = {'default_th_ownership_unit_id': self.id}
        action['display_name'] = _('Danh sách Mail (%s)') % self.name

        return action
