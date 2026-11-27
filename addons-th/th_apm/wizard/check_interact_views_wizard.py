from odoo import models, fields, api, tools
from lxml import html


class ThStaffInteractLogAPM(models.Model):
    _inherit = "th.staff.interact.log"

    th_origin_id = fields.Many2one("th.origin", string="Dòng sản phẩm", index=True, readonly=True)

    @api.model
    def _prepare_from_mail_message(self, message):
        vals = super()._prepare_from_mail_message(message)
        if vals and message.model == "th.apm" and message.res_id:
            apm = self.env["th.apm"].sudo().browse(message.res_id).exists()
            vals["th_origin_id"] = apm.th_origin_id.id if apm else False
        return vals


class ThCheckAllInteractWizardAPM(models.TransientModel):
    _inherit = "th.check.all.interact.wizard"

    def _domain_apm_th_user_ids(self):
        team = self.env['th.apm.team'].sudo().search([]).filtered(
            lambda t: self.env.uid in t.th_leader_ids.ids or self.env.uid in t.manager_id.ids)
        if team:
            return ['|', '|', ('id', 'in', team.mapped('th_member_ids').ids),
                    ('id', 'in', team.mapped('manager_id').ids), ('id', '=', self.env.uid)]
        else:
            return [('id', '=', self.env.uid)]

    def _get_current_module_domain(self):
        module = self.env['therp.module'].search([
            ('name', '=', 'APM')
        ], limit=1)
        return [('th_module_ids', 'in', [module.id])] if module else []

    th_apm_user_id = fields.Many2one(comodel_name='res.users', string='Nhân sự', domain=_domain_apm_th_user_ids)
    th_origin_id = fields.Many2one(string="Dòng sản phẩm", comodel_name="th.origin", domain=lambda self: self._get_current_module_domain())
    th_check_origin_only = fields.Boolean(string="Kiểm tra theo dòng sản phẩm", default=False)

    def th_apm_action_open_lognote_list(self):
        """ Mở list view chứa lognote theo điều kiện đã chọn """
        return {
            'type': 'ir.actions.act_window',
            'name': 'Danh sách Lognote',
            'view_mode': 'tree',
            'res_model': 'th.staff.interact.log',
            'domain': self.th_apm_get_domain_for_lognote(),
            'context': {'create': False, 'edit': False, 'delete': False},
            'view_id': self.env.ref('th_setup_parameters.th_staff_interact_log_view_tree').id,
        }

    def th_apm_get_domain_for_lognote(self):
        domain = [
            ('model', '=', 'th.apm'),
        ]
        if self.th_apm_user_id:
            domain.append(('user_id', '=', self.th_apm_user_id.id))

        if self.th_check_origin_only and self.th_origin_id:
            domain.append(('th_origin_id', '=', self.th_origin_id.id))

        return domain
