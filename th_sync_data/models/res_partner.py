from dateutil.relativedelta import relativedelta

from odoo import fields, models, api, _, exceptions
from odoo.exceptions import ValidationError
import xmlrpc.client
from odoo.exceptions import UserError
import json


class ResPartner(models.Model):
    _inherit = 'res.partner'


    def write(self, values):
        rec = super(ResPartner, self).write(values)
        for rec in self:
            if any(key in values and values[key] for key in ['phone', 'name', 'email']) and rec.th_lead_apm_count > 0 and not self._context.get(
                    'th_test_import', False):
                rec.th_sync_update_partner()
        return rec

    def th_sync_update_partner(self):
        log = ""
        server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'vmc')], limit=1,
                                                      order='id desc')
        try:
            if not server_api:
                raise ValidationError('Không tìm thấy server!')
            result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
            db = server_api.th_db_api
            uid_api = server_api.th_uid_api
            password = server_api.th_password

            for rec in self:
                partner_data = {
                    'userfullname': rec.name,
                    'phone': rec.phone,
                    'email': rec.email,
                }

                result = result_apis.execute_kw(db,uid_api, password,'res.partner', 'sambala_update_partner',[[],rec.th_customer_code, partner_data])

        except Exception as e:
            print(e)
            # Create error log
            # self.env['th.log.api'].create({
            #     'state': 'error',
            #     'th_model': str(self._name),
            #     'th_description': str(e) + log,
            #     'th_record_id': str(self.ids),
            #     'th_input_data': str('Error occurred while updating partner data'),
            #     'th_function_call': 'th_sync_update_partner',
            # })
            return False
        return True
