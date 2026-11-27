
from odoo import models, fields, api, exceptions, _
from odoo.exceptions import ValidationError


class ThCountryDistrict(models.Model):
    _name = 'th.new.address'
    _description = 'Bảng chuyển đổi địa chỉ mới'

    th_old_ward_code = fields.Char("Mã xã/phường cũ",index=True)
    th_old_ward_id = fields.Many2one('th.country.ward', "Tên xã/phường cũ", compute='_compute_th_old_ward_name', compute_sudo=True, store=True, index=True)
    th_old_district_code = fields.Char("Mã quận/huyện cũ", index=True)
    th_old_district_id = fields.Many2one('th.country.district', "Quận/Huyện cũ", compute='_compute_th_old_ward_name', compute_sudo=True, store=True, index=True)
    th_old_province_id = fields.Many2one('res.country.state', "Tỉnh cũ", compute='_compute_th_old_ward_name', compute_sudo=True,store=True,index=True)
    th_new_ward_code = fields.Char("Mã xã/phường mới")
    th_new_ward_id = fields.Many2one('th.new.wardname', "Tên xã/phường mới",compute='_compute_th_new_ward_code', compute_sudo=True,store=True,index=True)
    th_new_province_id = fields.Many2one('res.country.state', "Tỉnh mới",compute='_compute_th_new_ward_code', compute_sudo=True,store=True,index=True)

    @api.constrains("th_old_ward_code")
    def check_duplicate_th_old_ward_code(self):
        for rec in self:
            if self.env["th.new.address"].search(
                [("th_old_ward_code", "=", rec.th_old_ward_code), ("th_old_ward_code", "!=", False), ("id", "!=", rec.id)]
            ):
                raise ValidationError(f"Mã phường/xã cũ{rec.th_old_ward_code} đã tồn tại")

    @api.constrains("th_old_district_code")
    def check_duplicate_th_old_district_code(self):
        for rec in self:
            if self.env["th.new.address"].search(
                [("th_old_district_code", "=", rec.th_old_district_code), ("th_old_district_code", "!=", False), ("id", "!=", rec.id)]
            ):
                raise ValidationError(f"Mã quận/huyện cũ{rec.th_old_district_code} đã tồn tại")

    @api.depends('th_old_ward_code', 'th_old_district_code')
    def _compute_th_old_ward_name(self):
        for rec in self:
            if rec.th_old_ward_code:
                old_add = self.env['th.country.ward'].sudo().search([('th_ref','=',rec.th_old_ward_code)], limit=1)
                rec.th_old_ward_id = old_add.id
                rec.th_old_district_id = old_add.th_district_id.id
                rec.th_old_province_id = old_add.th_district_id.th_state_id.id
            elif rec.th_old_district_code:
                old_district = self.env['th.country.district'].sudo().search([('th_ref', '=', rec.th_old_district_code)], limit=1)
                rec.th_old_district_id = old_district.id
                rec.th_old_province_id = old_district.th_state_id.id
            else:
                rec.th_old_ward_id = False
                rec.th_old_district_id = False
                rec.th_old_province_id = False

    @api.depends('th_new_ward_code')
    def _compute_th_new_ward_code(self):
        for rec in self:
            if rec.th_new_ward_code:
                new_addr = self.env['th.new.wardname'].sudo().search([('th_code','=',rec.th_new_ward_code)], limit=1)
                rec.th_new_ward_id = new_addr.id
                rec.th_new_province_id = new_addr.th_new_province_id.id
            else:
                rec.th_new_ward_id = False
                rec.th_new_province_id = False








