# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

class ThLpm4Project(models.Model):
    _name = 'th.lpm4.project'
    _description = 'Dự án Hợp đồng & Thanh toán LPM4'
    _order = 'id desc'
    _rec_name = 'name'

    # 1. Liên kết 1-1 tới Dự án LPM1 gốc
    th_source_project_id = fields.Many2one(
        'th.project.lpm', 
        string='Dự án LPM1', 
        required=True, 
        ondelete='cascade', 
        index=True
    )

    # 2. Thông tin cơ bản kế thừa từ Dự án gốc
    name = fields.Char(related='th_source_project_id.name', string='Tên dự án', store=True, readonly=True)
    th_project_code = fields.Char(related='th_source_project_id.th_project_code', string='Mã dự án', store=True, readonly=True)
    th_origin_id = fields.Many2one(related='th_source_project_id.th_university_id', string='Đơn vị sử dụng (Trường)', store=True, readonly=True)
    th_course_ids = fields.One2many(
        'th.product.manufacturing',
        related='th_source_project_id.th_product_manufacturing_ids', 
        string='Danh mục Môn học / Khóa học dự kiến', 
        readonly=True
    )
    
    th_program_type = fields.Selection([
        ('long', 'Dài hạn'),
        ('short', 'Ngắn hạn')
    ], string='Loại chương trình', compute='_compute_program_type', store=True, readonly=True)

    # 3. Quan hệ One2many tới Hợp đồng & Phiếu thanh toán LPM4
    th_contract_ids = fields.One2many('th.lpm4.contract', 'project_id', string='Danh sách Hợp đồng')
    th_payment_ids = fields.One2many('th.lpm4.payment', 'project_id', string='Danh sách Phiếu thanh toán')
    th_sub_lecturer_ids = fields.Many2many(
        'th.lpm3.lecturer',
        'th_lpm4_project_sub_lecturer_rel',
        'project_id',
        'lecturer_id',
        string='Giảng viên phụ',
        compute='_compute_sub_lecturer_ids',
        store=True,
        readonly=True,
        help='Danh sách Giảng viên phụ tham gia các học phần/hợp đồng thuộc dự án này.'
    )

    _sql_constraints = [
        ('source_project_unique', 'unique(th_source_project_id)', 'Dự án LPM1 này đã được đồng bộ sang LPM4.')
    ]

    @api.depends('th_contract_ids.th_sub_lecturer_ids')
    def _compute_sub_lecturer_ids(self):
        for record in self:
            record.th_sub_lecturer_ids = record.th_contract_ids.mapped('th_sub_lecturer_ids')

    def name_get(self):
        result = []
        for record in self:
            code = record.th_project_code
            name = record.name or ''
            label = f"[{code}] {name}" if code else name
            result.append((record.id, label))
        return result

    @api.depends('th_origin_id', 'th_origin_id.th_module_ids', 'th_source_project_id', 'th_source_project_id.th_university_id.th_module_ids')
    def _compute_program_type(self):
        for record in self:
            origin = record.th_origin_id or (record.th_source_project_id.th_university_id if record.th_source_project_id else False)
            if origin and any(m.name == 'APM' for m in origin.th_module_ids):
                record.th_program_type = 'short'
            else:
                record.th_program_type = 'long'

    def action_view_contracts(self):
        self.ensure_one()
        action_xml_id = 'th_lpm4.action_th_lpm4_project_contracts_short' if self.th_program_type == 'short' else 'th_lpm4.action_th_lpm4_project_contracts_long'
        action = self.env['ir.actions.act_window'].with_context(active_id=self.id)._for_xml_id(action_xml_id)
        action['name'] = _('Hợp đồng thuộc Dự án: %s') % (self.display_name or self.name)
        action['context'] = {
            'active_id': self.id,
            'default_project_id': self.id,
            'default_th_source_project_id': self.th_source_project_id.id if self.th_source_project_id else False,
            'default_th_contract_type': self.th_program_type or 'long',
        }
        return action

    def action_view_payments(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window'].with_context(active_id=self.id)._for_xml_id('th_lpm4.action_th_lpm4_project_payments')
        action['name'] = _('Phiếu thanh toán thuộc Dự án: %s') % (self.display_name or self.name)
        action['context'] = {
            'active_id': self.id,
            'default_project_id': self.id,
            'search_default_project_id': self.id,
        }
        return action


class ThProjectLpmInherit(models.Model):
    _inherit = 'th.project.lpm'

    th_lpm4_project_id = fields.Many2one('th.lpm4.project', string='Dự án', compute='_compute_th_lpm4_info')

    def _compute_th_lpm4_info(self):
        project_model = self.env['th.lpm4.project'].sudo()
        for rec in self:
            proj = project_model.search([('th_source_project_id', '=', rec.id)], limit=1)
            rec.th_lpm4_project_id = proj.id if proj else False

    def action_transfer_lpm34(self):
        """Kế thừa nút Chuyển sang LPM34: Tự động khởi tạo Vỏ Dự án th.lpm4.project"""
        res = super().action_transfer_lpm34()
        project_model = self.env['th.lpm4.project'].sudo()
        for rec in self:
            proj = project_model.search([('th_source_project_id', '=', rec.id)], limit=1)
            if not proj:
                project_model.create({
                    'th_source_project_id': rec.id,
                })
        return res

    def action_view_lpm4_contracts(self):
        self.ensure_one()
        proj = self.env['th.lpm4.project'].sudo().search([('th_source_project_id', '=', self.id)], limit=1)
        if not proj:
            proj = self.env['th.lpm4.project'].sudo().create({
                'th_source_project_id': self.id,
            })
        return proj.action_view_contracts()

    def action_view_lpm4_payments(self):
        self.ensure_one()
        proj = self.env['th.lpm4.project'].sudo().search([('th_source_project_id', '=', self.id)], limit=1)
        if not proj:
            proj = self.env['th.lpm4.project'].sudo().create({
                'th_source_project_id': self.id,
            })
        return proj.action_view_payments()

    # Alias methods tương thích ngược
    def action_view_contracts(self):
        return self.action_view_lpm4_contracts()

    def action_view_payments(self):
        return self.action_view_lpm4_payments()


class ThProductManufacturingInherit(models.Model):
    _inherit = 'th.product.manufacturing'

    th_lpm4_contract_ids = fields.One2many(
        'th.lpm4.contract', 
        'th_source_course_id', 
        string='Hợp đồng LPM4'
    )
    th_lpm4_contract_count = fields.Integer(
        string='Số HĐ LPM4', 
        compute='_compute_lpm4_contract_info'
    )
    th_lpm4_contract_status = fields.Char(
        string='Tình trạng HĐ LPM4', 
        compute='_compute_lpm4_contract_info'
    )
    th_lpm4_lecturer_names = fields.Char(
        string='Giảng viên HĐ', 
        compute='_compute_lpm4_contract_info'
    )

    @api.depends('th_lpm4_contract_ids', 'th_lpm4_contract_ids.th_level_id', 'th_lpm4_contract_ids.th_contract_line_ids.th_lecturer_id')
    def _compute_lpm4_contract_info(self):
        for rec in self:
            rec.th_lpm4_contract_count = len(rec.th_lpm4_contract_ids)
            if not rec.th_lpm4_contract_ids:
                rec.th_lpm4_contract_status = _('Chưa có HĐ')
                rec.th_lpm4_lecturer_names = ''
            else:
                statuses = []
                lecturers = []
                for c in rec.th_lpm4_contract_ids:
                    level_name = c.th_level_id.display_name if c.th_level_id else (c.th_level_code or '')
                    statuses.append(f"{c.display_name or c.name} [{level_name}]")
                    for line in c.th_contract_line_ids:
                        if line.th_lecturer_id and line.th_lecturer_id.name:
                            lecturers.append(line.th_lecturer_id.name)
                rec.th_lpm4_contract_status = ', '.join(statuses)
                rec.th_lpm4_lecturer_names = ', '.join(list(dict.fromkeys(lecturers)))

    def action_view_lpm4_contracts(self):
        self.ensure_one()
        is_short = bool(self.th_c1 or self.th_c2 or (self.th_units_used_id and any(m.name == 'APM' for m in self.th_units_used_id.th_module_ids)))
        action_xml_id = 'th_lpm4.action_th_lpm4_course_contracts_short' if is_short else 'th_lpm4.action_th_lpm4_course_contracts_long'
        action = self.env['ir.actions.act_window'].with_context(active_id=self.id)._for_xml_id(action_xml_id)
        action['name'] = _('Hợp đồng của môn: %s') % (self.th_project_template_id.name if self.th_project_template_id else (self.th_course_code or ''))
        lpm4_proj = self.th_project_lpm_id.th_lpm4_project_id if hasattr(self.th_project_lpm_id, 'th_lpm4_project_id') else False
        action['context'] = {
            'active_id': self.id,
            'default_th_source_course_id': self.id,
            'default_project_id': lpm4_proj.id if lpm4_proj else False,
            'default_th_contract_type': 'short' if is_short else 'long',
        }
        return action
