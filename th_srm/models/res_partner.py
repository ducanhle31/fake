from odoo import api, fields, models
import json

class ResPartner(models.Model):
    _inherit = 'res.partner'

    th_srm_lead_ids = fields.One2many("th.student", 'th_partner_id', string="Cơ hội SRM")
    th_lead_srm_count = fields.Integer(string="Cơ hội SRM",compute="_compute_th_lead_srm_count")
    readonly_domain = fields.Char(compute="_compute_readonly_domain")

    @api.depends('th_srm_lead_ids')
    def _compute_th_lead_srm_count(self):
        for rec in self:
            rec.th_lead_srm_count = len(rec.sudo().th_srm_lead_ids)

    def th_action_view_srm_lead(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Cơ hội SRM',
            'view_mode': 'tree,form',
            'res_model': 'th.student',
            'target': 'current',
            'domain': [('th_partner_id', '=', self.id)],
            'context': {'create': False}
        }

    @api.onchange('name')
    def _onchange_name_srm(self):
        srm_lead = self.env['th.student'].sudo().search([('th_partner_id', 'in', self.ids)])
        if srm_lead:
            for rec in srm_lead:
                old_name = rec.name
                if old_name:
                    split_name = old_name.split(']')
                    if len(split_name) >= 2:
                        split_name[1] = self.name
                        rec.name = '] '.join(split_name)
                else:
                    rec.name = "[" + rec.th_code + "] " + self.name

    def _compute_readonly_domain(self):
        for rec in self:
            if not rec.env.user.has_group('base.group_system'):
                rec.readonly_domain = json.dumps(
                    [('th_module_ids', 'in', self.env.ref('th_setup_parameters.th_crm_module').ids),
                     ('th_module_ids', 'in', self.env.ref('th_setup_parameters.th_srm_module').ids)])
            else:
                rec.readonly_domain = False
