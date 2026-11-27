from odoo import fields, models, api, exceptions, _
from odoo.exceptions import ValidationError
import json


class ThFormioBuilderFieldFefault(models.Model):
    _inherit = 'th.formio.builder.field.aff.default'
    _description = ''

    th_crm_team_ids = fields.Many2many(comodel_name='crm.team', string='Đội chăm sóc CRM', copy=True)
    th_domain_crm_team = fields.Char(compute='_compute_crm_team_domain')
    th_dividing_ring_id = fields.Many2one(comodel_name="th.dividing.ring", string="Vòng chia")
    th_status_group_id = fields.Many2one(comodel_name="th.status.category", string="Nhóm tình trạng", domain="[('th_type', '=', th_module)]", tracking=True, copy=False)
    th_status_detail_id = fields.Many2one(comodel_name="th.status.detail",
                                          domain="[('th_status_category_id', '=?', th_status_group_id),('th_type', '=', th_module)]",
                                          string="Trạng thái chi tiết", tracking=True, copy=False)
    th_is_multi_field = fields.Boolean(
        string="Cấu hình nhiều trường",
        default=False,
        help="Tích chọn để cấu hình nhiều trường theo vòng chia"
    )
    th_field_line_ids = fields.One2many(
        comodel_name='th.formio.builder.field.aff.default.line',
        inverse_name='th_formio_default_id',
        string='Danh sách cấu hình trường'
    )

    @api.onchange('th_is_multi_field')
    def th_onchange_is_multi_field(self):
        """Reset các trường liên quan khi thay đổi chế độ cấu hình nhiều trường"""
        if self.th_is_multi_field:
            self.th_origin_id = False
            self.th_dividing_ring_id = False
        else:
            self.th_field_line_ids = [(5, 0, 0)]  # Xóa tất cả lines

    def write(self, values):
        # Add code here
        res = super(ThFormioBuilderFieldFefault, self).write(values)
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

    def action_assign_leads_crm(self):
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

    @api.constrains('th_field_line_ids')
    def _th_check_duplicate_origin_id(self):
        """Kiểm tra không được phép có 2 th_origin_id tròng cùng uuid"""
        for rec in self:
            if rec.th_field_line_ids:
                origin_ids = []
                for line in rec.th_field_line_ids:
                    if line.th_origin_id:
                        if line.th_origin_id.id in origin_ids:
                            raise ValidationError(
                                _("Trường học '%s' không được phép trùng lặp trong danh sách trường học!") % line.th_origin_id.name
                            )
                        origin_ids.append(line.th_origin_id.id)
