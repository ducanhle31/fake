from odoo import fields, models, api, exceptions, _
import json


class FieldDefault(models.Model):
    _name = "th.formio.builder.field.default.crm"
    _description = "Thông tin mặc định trên formio CRM"

    def _th_module_crm(self):
        crm_origin_ids = self.env.ref('th_setup_parameters.th_crm_module')
        return [('th_module_ids', 'in', crm_origin_ids.ids)]

    th_formio_builder_id = fields.Many2one(comodel_name="formio.builder", string="Formio")
    th_default_value = fields.Char(string="", default='Giá trị mặc định', readonly=1)
    th_ownership_unit_id = fields.Many2one(comodel_name="th.ownership.unit", domain=[('th_code', '!=', 'aum')],
                                           string="Đơn vị sở hữu")
    th_partner_group_id = fields.Many2one(comodel_name="prm.partner.group", string="Nhóm đối tác")
    th_partner_source_id = fields.Many2one(comodel_name="prm.partner.source", string="Nguồn đối tác")
    th_caregiver_ids = fields.Many2many(comodel_name="res.users", string="Người chăm sóc", domain=lambda self: [
        ('groups_id', '=', self.env.ref('th_crm.th_group_user_crm').id)])
    th_status_category_id = fields.Many2one(comodel_name="th.status.category", string="Tình trạng gọi")
    th_flag = fields.Char(string="Cờ")
    th_crm_team_ids = fields.Many2many(comodel_name='crm.team', string='Đội chăm sóc')
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Trường học", domain=_th_module_crm)
    th_domain_crm_team = fields.Char(compute='_compute_crm_team_domain')

    @api.model
    def create(self, values):
        # Add code here
        values['th_flag'] = json.dumps([0, False])
        return super(FieldDefault, self).create(values)

    def write(self, values):
        # Add code here
        res = super(FieldDefault, self).write(values)
        for rec in self:
            if values.get('th_crm_team_ids'):
                team_ids = rec.th_crm_team_ids.ids
                team_ids.sort()
                th_flag = json.loads(rec.th_flag)
                team_id = th_flag[1]
                if not team_id:
                    return res
                if team_id in team_ids:
                    rec.th_flag = json.dumps([team_ids.index(team_id), team_id])
                    return res
                if len(team_ids) == 0 or max(team_ids) < team_id:
                    flag = 0
                    rec.th_flag = json.dumps([flag, False])
                    return res
                for index, team in enumerate(team_ids):
                    if team > team_id:
                        rec.th_flag = json.dumps([index, team])
                        return res
        return res

    def action_assign_leads(self):
        for rec in self:
            team_ids = rec.th_crm_team_ids.ids
            team_ids.sort()
            th_flag = json.loads(rec.th_flag)
            flag = th_flag[0]
            result = team_ids[flag]
            flag = (flag + 1) % len(team_ids)
            rec.sudo().th_flag = json.dumps([flag, team_ids[flag]])
            return result

    @api.depends('th_origin_id')
    def _compute_crm_team_domain(self):
        for rec in self:
            domain = []
            if rec.th_origin_id:
                th_crm_team = self.env['crm.team'].search([('th_origin_id', '=', rec.th_origin_id.id)]).ids
                domain.append(('id', 'in', th_crm_team))
            rec.th_domain_crm_team = json.dumps(domain)