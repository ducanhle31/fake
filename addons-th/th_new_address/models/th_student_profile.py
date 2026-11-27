from odoo import models, fields, api

class ThStudentProfile(models.Model):
    _inherit = 'th.student.profile'

    th_new_label_street = fields.Char(string='Địa chỉ sau sáp nhập', tracking=True)
    th_new_street = fields.Char('Địa chỉ sau sáp nhập', tracking=True)
    th_new_state_id = fields.Many2one('res.country.state', string='Tỉnh/TP (Mới)',compute='_compute_partner_address_new_values', inverse='_inverse_th_new_state_id')
    th_new_ward_id = fields.Many2one('th.new.wardname', string='Phường/Xã (Mới)', compute='_compute_partner_address_new_values', inverse='_inverse_th_new_ward_id')

    th_permanent_new_label_street = fields.Char(string='Hộ khẩu thường trú sau sáp nhập', tracking=True)
    th_permanent_new_street = fields.Char('Hộ khẩu thường trú sau sáp nhập', tracking=True)
    th_permanent_new_wardname_id = fields.Many2one(
        'th.new.wardname',
        string="Tên Xã/phường mới (Địa chỉ thường trú)",
        compute='_compute_partner_address_new_values',
        inverse='_inverse_th_permanent_new_wardname_id',
        tracking=True
    )
    th_permanent_new_province_id = fields.Many2one(
        'res.country.state',
        string="Tỉnh (Địa chỉ thường trú)",
        compute='_compute_partner_address_new_values',
        domain="[('country_id', '=?', th_permanent_country_id)]",
        inverse='_inverse_th_permanent_new_province_id',
        tracking=True
    )
    th_permanent_country_id = fields.Many2one(
        "res.country",
        string="Quốc gia",
        store=True,
        readonly=False
    )



    th_permanent_new_label_street = fields.Char(string='Hộ khẩu thường trú sau sáp nhập', tracking=True)
    th_permanent_new_street = fields.Char('Hộ khẩu thường trú sau sáp nhập', tracking=True)
    th_permanent_new_wardname_id = fields.Many2one(
        'th.new.wardname',
        string="Tên Xã/phường mới (Địa chỉ thường trú)",
        compute='_compute_partner_address_new_values',
        domain = "[('th_new_province_id', '=', th_permanent_new_province_id)]",
        inverse='_inverse_th_permanent_new_wardname_id',
        tracking=True
    )
    th_permanent_new_province_id = fields.Many2one(
        'res.country.state',
        string="Tỉnh (Địa chỉ thường trú)",
        compute='_compute_partner_address_new_values',
        domain="[('country_id', '=?', th_permanent_country_id)]",
        inverse='_inverse_th_permanent_new_province_id',
        tracking=True
    )
    th_permanent_country_id = fields.Many2one(
        "res.country",
        string="Quốc gia",
        store=True,
        readonly=False
    )

    @api.depends('th_partner_id')
    def _compute_partner_address_new_values(self):
        for lead in self:
            lead.th_new_state_id = lead.th_partner_id.th_new_province_id.id if lead.th_partner_id else False
            lead.th_new_ward_id = lead.th_partner_id.th_new_wardname_id.id if lead.th_partner_id else False
            lead.th_permanent_new_wardname_id = lead.th_partner_id.th_permanent_new_wardname_id.id if lead.th_partner_id else False
            lead.th_permanent_new_province_id = lead.th_partner_id.th_permanent_new_province_id.id if lead.th_partner_id else False

    def _inverse_th_new_ward_id(self):
        for rec in self:
            rec.th_partner_id.th_new_wardname_id = rec.th_new_ward_id.id if rec.th_new_ward_id else False


    def _inverse_th_permanent_new_wardname_id(self):
        for rec in self:
            rec.th_partner_id.th_permanent_new_wardname_id = rec.th_permanent_new_wardname_id.id if rec.th_permanent_new_wardname_id else False

    def _inverse_th_permanent_new_province_id(self):
        for rec in self:
            rec.th_partner_id.th_permanent_new_province_id = rec.th_permanent_new_province_id.id if rec.th_permanent_new_province_id else False

    def _inverse_th_permanent_new_wardname_id(self):
        for rec in self:
            if rec.th_permanent_new_wardname_id:
                rec.th_partner_id.th_permanent_new_wardname_id = rec.th_permanent_new_wardname_id.id

    def _inverse_th_permanent_new_province_id(self):
        for rec in self:
            if rec.th_permanent_new_province_id:
                rec.th_partner_id.th_permanent_new_province_id = rec.th_permanent_new_province_id

    def _inverse_th_new_state_id(self):
        for rec in self:
            rec.th_partner_id.th_new_province_id = rec.th_new_state_id.id if rec.th_new_state_id else False

    @api.onchange('th_ward_id')
    def onchange_th_ward_id(self):
        if self.th_ward_id:
            self.th_district_id = self.th_ward_id.th_district_id.id
            self.th_state_id = self.th_district_id.th_state_id.id
            self.th_country_id = self.th_state_id.country_id.id

    @api.onchange('th_district_id')
    def onchange_th_district_id(self):
        if self.th_district_id:
            self.th_state_id = self.th_district_id.th_state_id.id
            self.th_country_id = self.th_state_id.country_id.id
        if self.th_district_id != self.th_ward_id.th_district_id:
            self.th_ward_id = False

    @api.onchange('th_state_id')
    def onchange_th_state_id(self):
        if self.th_state_id:
            self.th_country_id = self.th_state_id.country_id.id
        if self.th_state_id != self.th_district_id.th_state_id:
            self.th_district_id = False

    @api.onchange('th_new_ward_id')
    def onchange_th_new_ward_id_new(self):
        if self.th_new_ward_id:
            self.th_new_state_id = self.th_new_ward_id.th_new_province_id.id

    @api.onchange('th_permanent_new_wardname_id')
    def onchange_th_permanent_new_wardname_id_new(self):
        if self.th_permanent_new_wardname_id:
            self.th_permanent_new_province_id = self.th_permanent_new_wardname_id.th_new_province_id.id

    @api.onchange('th_new_state_id')
    def onchange_th_new_state_id_new(self):
        if self.th_new_state_id and self.th_new_ward_id and self.th_new_state_id != self.th_new_ward_id.th_new_province_id:
            self.th_new_ward_id = False

    @api.onchange('th_permanent_new_province_id')
    def onchange_th_permanent_new_province_id_new(self):
        if self.th_permanent_new_province_id and self.th_permanent_new_wardname_id and self.th_permanent_new_province_id != self.th_permanent_new_wardname_id.th_new_province_id:
            self.th_permanent_new_wardname_id = False

    # cập nhật tự động từ cũ sang mới


