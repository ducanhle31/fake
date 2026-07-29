from odoo import fields, models, api, _


class ResPartner(models.Model):
    _inherit = "res.partner"

    th_new_wardname_id = fields.Many2one(
        'th.new.wardname',
        string="Tên Xã/phường mới",
        tracking=True
    )
    th_new_province_id = fields.Many2one(
        'res.country.state',
        string="Tỉnh mới",
        domain="[('country_id', '=?', country_id)]",tracking=True
    )

    th_permanent_new_wardname_id = fields.Many2one(
        'th.new.wardname',
        string="Tên Xã/phường mới (Địa chỉ thường trú)",
        tracking=True
    )
    th_permanent_new_province_id = fields.Many2one(
        'res.country.state',
        string="Tỉnh (Địa chỉ thường trú)",
        domain="[('country_id', '=?', th_permanent_country_id)]", tracking=True
    )
    th_permanent_country_id = fields.Many2one(
        "res.country",
        string="Quốc gia",
        store=True,
        readonly=False
    )
    th_type_address = fields.Selection(selection=[('old_add', 'Trước sáp nhập'), ('new_add', 'Sau sáp nhập')],
                                       string="Địa chỉ", default='old_add')
    th_ward_id = fields.Many2one()

    @api.onchange('th_new_wardname_id')
    def onchange_th_new_wardname_id(self):
        if self.th_new_wardname_id:
            self.th_new_province_id = self.th_new_wardname_id.th_new_province_id.id
            self.country_id = self.th_new_wardname_id.th_new_province_id.country_id.id
        else:
            self.th_new_province_id = False
            self.country_id = False

    @api.onchange('th_new_province_id')
    def _onchange_th_new_province_id(self):
        for rec in self:
            # Xóa xã/phường nếu khác tỉnh
            if rec.th_new_wardname_id and \
                    rec.th_new_wardname_id.th_new_province_id != rec.th_new_province_id:
                rec.th_new_wardname_id = False
        return {
            'domain': {
                'th_new_wardname_id': [
                    ('th_new_province_id', '=', self.th_new_province_id.id or False)
                ]
            }
        }

    @api.onchange('th_permanent_new_wardname_id')
    def onchange_th_permanent_new_wardname_id(self):
        if self.th_permanent_new_wardname_id:
            self.th_permanent_new_province_id = self.th_permanent_new_wardname_id.th_new_province_id.id
            self.th_permanent_country_id = self.th_permanent_new_wardname_id.th_new_province_id.country_id.id
        else:
            self.th_permanent_new_province_id = False
            self.th_permanent_country_id = False

    @api.onchange('th_permanent_new_province_id')
    def _onchange_th_permanent_new_province_id(self):
        for rec in self:
            # Xóa xã/phường nếu khác tỉnh
            if rec.th_permanent_new_wardname_id and \
                    rec.th_permanent_new_wardname_id.th_new_province_id != rec.th_permanent_new_province_id:
                rec.th_permanent_new_wardname_id = False
        return {
            'domain': {
                'th_permanent_new_wardname_id': [
                    ('th_new_province_id', '=', self.th_permanent_new_province_id.id or False)
                ]
            }
        }

    @api.onchange('country_id')
    def onchange_th_country_id(self):
        if self.country_id != self.th_new_province_id.country_id:
            self.th_new_province_id = False

    # lệnh update địa chỉ cũ sang địa chỉ mới

    def th_cron_job_update_new_address_vn(self, limit=0):
        all_partner = self.env['res.partner'].search(
            [('country_id', '=', self.env.ref('base.vn').id), ('th_new_wardname_id', '=', False),
             '|',('th_ward_id', '!=', False), ('th_district_id', '!=', False)],
            limit=limit if limit != 0 else 1000)
        all_partner_count = self.env['res.partner'].search_count(
            [('country_id', '=', self.env.ref('base.vn').id), ('th_new_wardname_id', '=', False),
             '|',('th_ward_id', '!=', False), ('th_district_id', '!=', False)],
            limit=limit if limit != 0 else 1000)
        partner_list = []
        for i in range(0, all_partner_count, 100):
            # self.env['res.partner'].search([('country_id', '=', self.env.ref('base.vn').id)])[i:i + 100].th_update_new_address()
            partner_list.append(all_partner[i:i + 100])
        for data in partner_list:
            data.with_delay().th_update_new_address()

    def th_cron_job_update_permanent_new_address_vn(self, limit=0):
        all_partner = self.env['res.partner'].search(
            [('country_id', '=', self.env.ref('base.vn').id), ('th_permanent_new_wardname_id', '=', False),
             '|', ('th_ward_permanent_id', '!=', False), ('th_district_permanent_id', '!=', False)],
            limit=limit if limit != 0 else 1000)
        all_partner_count = self.env['res.partner'].search_count(
            [('country_id', '=', self.env.ref('base.vn').id), ('th_permanent_new_wardname_id', '=', False),
             '|', ('th_ward_permanent_id', '!=', False), ('th_district_permanent_id', '!=', False)],
            limit=limit if limit != 0 else 1000)
        partner_list = []
        for i in range(0, all_partner_count, 100):
            partner_list.append(all_partner[i:i + 100])
        for data in partner_list:
            data.with_delay().th_update_permanent_new_address()

    def th_update_new_address(self):
        for rec in self:
            if rec.th_ward_id:
                new_add = self.env['th.new.address'].search([("th_old_ward_id", '=', rec.th_ward_id.id)], limit=1)
                if new_add:
                    rec.th_new_wardname_id = new_add.th_new_ward_id.id
                    rec.th_new_province_id = new_add.th_new_province_id.id
                else:
                    continue
            elif rec.th_district_id:
                new_add = self.env['th.new.address'].search([("th_old_district_id", '=', rec.th_district_id.id)],
                                                            limit=1)
                if new_add:
                    rec.th_new_wardname_id = new_add.th_new_ward_id.id
                    rec.th_new_province_id = new_add.th_new_province_id.id
                else:
                    continue
            else:
                continue

    def th_update_permanent_new_address(self):
        for rec in self:
            if rec.th_ward_permanent_id:
                new_add = self.env['th.new.address'].search([("th_old_ward_id", '=', rec.th_ward_permanent_id.id)], limit=1)
                if new_add:
                    rec.th_permanent_new_wardname_id = new_add.th_new_ward_id.id
                    rec.th_permanent_new_province_id = new_add.th_new_province_id.id
                    rec.th_permanent_country_id = new_add.th_new_province_id.country_id.id
                else:
                    continue
            elif rec.th_district_permanent_id:
                new_add = self.env['th.new.address'].search([("th_old_district_id", '=', rec.th_district_permanent_id.id)],
                                                            limit=1)
                if new_add:
                    rec.th_permanent_new_wardname_id = new_add.th_new_ward_id.id
                    rec.th_permanent_new_province_id = new_add.th_new_province_id.id
                    rec.th_permanent_country_id = new_add.th_new_province_id.country_id.id
                else:
                    continue
            else:
                continue

    @api.onchange('th_ward_id')
    def onchange_th_ward_id(self):
        super(ResPartner, self).onchange_th_ward_id()
        if self.th_ward_id:
            new_add = self.env['th.new.address'].search([("th_old_ward_id", '=', self.th_ward_id.id)], limit=1)
            if new_add:
                self.th_new_wardname_id = new_add.th_new_ward_id.id
                self.th_new_province_id = new_add.th_new_province_id.id
            else:
                self.th_new_wardname_id = False
                self.th_new_province_id = False

    @api.onchange('th_district_id')
    def onchange_th_district_id(self):
        super(ResPartner, self).onchange_th_district_id()
        new_add = self.env['th.new.address'].search([("th_old_district_id", '=', self.th_district_id.id)],
                                                    limit=1)
        if new_add and not self.th_ward_id:
            self.th_new_wardname_id = new_add.th_new_ward_id.id
            self.th_new_province_id = new_add.th_new_province_id.id

    @api.onchange('th_ward_permanent_id')
    def onchange_th_ward_permanent_id(self):
        super(ResPartner, self).onchange_th_ward_permanent_id()
        if self.th_ward_permanent_id:
            new_add = self.env['th.new.address'].search([("th_old_ward_id", '=', self.th_ward_permanent_id.id)], limit=1)
            if new_add:
                self.th_permanent_new_wardname_id = new_add.th_new_ward_id.id
                self.th_permanent_new_province_id = new_add.th_new_province_id.id
            else:
                self.th_permanent_new_wardname_id = False
                self.th_permanent_new_province_id = False


    @api.onchange('th_district_permanent_id')
    def onchange_th_district_permanent_id(self):
        super(ResPartner, self).onchange_th_district_permanent_id()
        new_add = self.env['th.new.address'].search([("th_old_district_id", '=', self.th_district_permanent_id.id)],
                                                    limit=1)
        if new_add and not self.th_ward_permanent_id:
            self.th_permanent_new_wardname_id = new_add.th_new_ward_id.id
            self.th_permanent_new_province_id = new_add.th_new_province_id.id



    #
    # @api.onchange('country_id')
    # def onchange_th_country_id(self):
    #     if self.country_id != self.state_id.country_id:
    #         self.state_id = False

    def cron_fix_th_type_address(self, limit):
        partners = self.env['res.partner'].search([
            ('th_type_address', '=', False)
        ], limit = limit)

        partners.write({
            'th_type_address': 'old_add'
        })
