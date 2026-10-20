# -*- coding: utf-8 -*-
from odoo import models, fields

class CustomerLookupUnifiedLine(models.TransientModel):
    _name = 'th.customer.lookup.unified.line'
    _description = 'Bảng Thống kê Tổng hợp Tra cứu Lễ tân'

    wizard_id = fields.Many2one('th.customer.lookup.wizard', string='Wizard', ondelete='cascade')
    module_type = fields.Selection([
        ('crm', 'Tuyển sinh'),
        ('apm', 'Ngắn hạn'),
        ('srm', 'Dài hạn')
    ], string='Phân hệ')
    record_code = fields.Char(string='Mã / Tên hồ sơ')
    partner_name = fields.Char(string='Tên KH / Sinh Viên')
    consultant_id = fields.Many2one('res.users', string='Người phụ trách')
    consultant_phone = fields.Char(string='SĐT Người phụ trách')
    team_manager_id = fields.Many2one('res.users', string='Quản lý nhóm')
    team_manager_name = fields.Char(string='Quản lý nhóm')
    team_manager_phone = fields.Char(string='SĐT Quản lý nhóm')
    team_or_class = fields.Char(string='Đội ngũ / Lớp')
    university_display = fields.Char(string='Trường / Dòng sản phẩm')
    major_id = fields.Many2one('th.major', string='Ngành học')
    product_ids = fields.Many2many('product.product', string='Sản phẩm')
    product_or_major = fields.Char(string='Ngành / Sản phẩm đăng ký')
    status_display = fields.Char(string='Trạng thái')


class CustomerLookupCrmLine(models.TransientModel):
    _name = 'th.customer.lookup.crm.line'
    _description = 'Kết quả Tra cứu CRM (Tư vấn tuyển sinh)'

    wizard_id = fields.Many2one('th.customer.lookup.wizard', string='Wizard', ondelete='cascade')
    lead_id = fields.Many2one('crm.lead', string='Cơ hội CRM')
    lead_code = fields.Char(string='Mã / Tên cơ hội')
    consultant_id = fields.Many2one('res.users', string='Người tư vấn (TVTS)')
    consultant_phone = fields.Char(string='SĐT Người tư vấn')
    team_manager_id = fields.Many2one('res.users', string='Quản lý nhóm')
    team_manager_phone = fields.Char(string='SĐT Quản lý nhóm')
    team_id = fields.Many2one('crm.team', string='Đội tư vấn')
    university_id = fields.Many2one('th.origin', string='Trường học đăng ký')
    major_id = fields.Many2one('th.major', string='Ngành học')
    stage_name = fields.Char(string='Trạng thái')


class CustomerLookupApmLine(models.TransientModel):
    _name = 'th.customer.lookup.apm.line'
    _description = 'Kết quả Tra cứu APM (Sau chốt)'

    wizard_id = fields.Many2one('th.customer.lookup.wizard', string='Wizard', ondelete='cascade')
    apm_id = fields.Many2one('th.apm', string='Cơ hội APM')
    apm_code = fields.Char(string='Mã / Tên APM')
    consultant_id = fields.Many2one('res.users', string='Cán bộ APM phụ trách')
    consultant_phone = fields.Char(string='SĐT Cán bộ APM')
    team_manager_id = fields.Many2one('res.users', string='Quản lý nhóm')
    team_manager_phone = fields.Char(string='SĐT Quản lý nhóm')
    team_id = fields.Many2one('th.apm.team', string='Đội chăm sóc APM')
    university_id = fields.Many2one('th.origin', string='Trường học đăng ký')
    stage_name = fields.Char(string='Trạng thái mối quan hệ')
    status_detail_name = fields.Char(string='Trạng thái chi tiết')


class CustomerLookupSrmLine(models.TransientModel):
    _name = 'th.customer.lookup.srm.line'
    _description = 'Kết quả Tra cứu SRM (Chăm sóc sinh viên)'

    wizard_id = fields.Many2one('th.customer.lookup.wizard', string='Wizard', ondelete='cascade')
    ticket_id = fields.Many2one('th.tuition.ticket', string='Phiếu thu học phí')
    ticket_code = fields.Char(string='Mã phiếu HP')
    student_code = fields.Char(string='Mã sinh viên')
    consultant_id = fields.Many2one('res.users', string='Người chăm sóc SRM')
    consultant_phone = fields.Char(string='SĐT Người chăm sóc')
    team_manager_id = fields.Many2one('res.users', string='Quản lý nhóm')
    team_manager_phone = fields.Char(string='SĐT Quản lý nhóm')
    university_id = fields.Many2one('th.origin', string='Trường học')
    major_id = fields.Many2one('th.major', string='Ngành học')
    class_name = fields.Char(string='Lớp học')
    fee_status = fields.Char(string='Trạng thái học phí')
