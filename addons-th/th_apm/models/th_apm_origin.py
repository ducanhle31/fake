from odoo import fields, models, api

class ThApmOrigin(models.Model):
    _inherit = "th.origin"
    
    th_is_synchronized = fields.Boolean(string="Được đồng bộ", default=False, help="Đánh dấu dòng sản phẩm này đã được đồng bộ")
    th_use_duplicate_check = fields.Boolean(string="Sử dụng check trùng", default=False,help="Đánh dấu sử dụng kiểm tra trùng lặp cho dòng sản phẩm này")
    th_program_management_apm_ids = fields.Many2many('res.users',
                                                     string='Quản lý chương trình APM',
                                                     relation="th_program_management_apm",
                                                     domain=lambda self: [
                                                         ('groups_id', 'in', [
                                                             self.env.ref('th_apm.group_apm_leader').id,
                                                             self.env.ref('th_apm.group_apm_administrator').id
                                                         ])
                                                     ])
