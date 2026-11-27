import logging

import xmlrpc

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)

state = [('yes', 'Đã đẩy'), ('no', 'Chưa đẩy'), ('not_pull', 'Đẩy lỗi')]


class ResPartner(models.Model):
    _inherit = "res.partner"

    country_id = fields.Many2one('res.country', default=lambda x: x.env.ref('base.vn'))
    th_api_state = fields.Boolean(string='Đã đẩy', default=True)
    th_contact_type_ids = fields.Many2many("th.contact.type", string="Loại liên hệ")

    # def write(self, values):
    #     self.change_value(values)
    #     return super(ResPartner, self).write(values)

    def change_value(self, values):
        if not self.id:
            return False
        server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1, order='id desc')
        if not server_api:
            return False
        try:
            result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
            result_apis.execute_kw(server_api.th_db_api, server_api.th_uid_api, server_api.th_password, 'res.partner', 'check_access_rights', ['read'], {'raise_exception': False})
            partner_exist = result_apis.execute_kw(server_api.th_db_api, server_api.th_uid_api, server_api.th_password, 'res.partner', 'search', [[['th_partner_samp', '=', self.id]]])
            if partner_exist:
                vals = {}
                if values.get('phone', False):
                    vals['phone'] = values.get('phone', False)
                if values.get('email', False):
                    vals['email'] = values.get('email', False)
                if values.get('th_phone_2', False):
                    vals['th_phone_2'] = values.get('th_phone_2', False)
                if values.get('vat', False):
                    vals['vat'] = values.get('vat', False)

                if values.get('country_id', False):
                    vals['th_country'] = self.env['res.country'].browse(values.get('country_id')).name
                if values.get('th_district_id', False):
                    vals['th_district'] = self.env['th.country.district'].browse(values.get('th_district_id')).name
                if values.get('th_ward_id', False):
                    vals['th_ward'] = self.env['th.country.ward'].browse(values.get('th_ward_id')).name

                if values.get('th_citizen_identification', False):
                    vals['th_citizen_identification'] = values.get('th_citizen_identification', False)
                if values.get('th_date_identification', False):
                    vals['th_date_identification'] = values.get('th_date_identification', False)
                if values.get('th_place_identification', False):
                    vals['th_place_identification'] = values.get('th_place_identification', False)

                if values.get('th_bank', False):
                    vals['th_bank'] = values.get('th_bank', False)
                if values.get('th_account_name', False):
                    vals['th_account_name'] = values.get('th_account_name', False)
                if values.get('th_account_number', False):
                    vals['th_account_number'] = values.get('th_account_number', False)
                if values.get('th_account_branch', False):
                    vals['th_account_branch'] = values.get('th_account_branch', False)

                if values.get('th_tax_no', False):
                    vals['th_tax_no'] = values.get('th_tax_no', False)
                if values.get('th_gender', False):
                    vals['th_gender'] = values.get('th_gender', False)

                result_apis.execute_kw(server_api.th_db_api, server_api.th_uid_api, server_api.th_password, 'res.partner', 'write', [partner_exist, vals])

        except Exception as e:
            if e:
                _logger.exception('%s %s', 'Error API Pull', e)
                values["th_api_state"] = False
