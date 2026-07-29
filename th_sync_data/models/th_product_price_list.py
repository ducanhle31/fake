from dateutil.relativedelta import relativedelta

from odoo import fields, models, api, _, exceptions
from odoo.exceptions import ValidationError
import xmlrpc.client
from odoo.exceptions import UserError
import json


class ProductPricelist(models.Model):
    _inherit = 'product.pricelist'

    th_e2_product_price_list_id = fields.Integer("ID bảng giá e2", copy=False)
    th_is_short_pricelist = fields.Boolean('Là bảng giá ngắn hạn', copy=False)
    th_is_affiliate = fields.Boolean('đồng bộ', copy=False)

    @api.constrains('th_is_short_pricelist')
    def constaint_check_th_is_short_pricelist(self):
        vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
        vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')

        for rec in self:
            if rec.th_is_short_pricelist:
                # Check VSTEP
                if rec.th_origin_id.id == vstep_origin.id:
                    exists = self.search([
                        ('th_is_short_pricelist', '=', True),
                        ('th_origin_id', '=', vstep_origin.id),
                        ('id', '!=', rec.id),
                    ], limit=1)
                    if exists:
                        raise ValidationError(_('Đã tồn tại bảng giá VSTEP ngắn hạn. Không thể tạo thêm bảng giá.'))

                # Check VMC
                if rec.th_origin_id.id == vmc_origin.id:
                    exists = self.search([
                        ('th_is_short_pricelist', '=', True),
                        ('th_origin_id', '=', vmc_origin.id),
                        ('id', '!=', rec.id),
                    ], limit=1)
                    if exists:
                        raise ValidationError(_('Đã tồn tại bảng giá VMC ngắn hạn. Không thể tạo thêm bảng giá.'))



    @api.model_create_multi
    def create(self, vals_list):
        res = super(ProductPricelist, self).create(vals_list)
        for rec in res:
            if rec.th_is_short_pricelist and not self._context.get('th_test_import', False):
                rec.th_get_data_product_pricelist_apm()
                # rec.item_ids.with_context(no_update=True).write({'th_synchronized': True})
        return res

    def write(self, vals):
        res = super(ProductPricelist, self).write(vals)
        for rec in self:
            if (rec.th_is_short_pricelist and vals.get('item_ids', False) or vals.get('th_is_short_pricelist')) and not self._context.get('th_test_import', False):
                rec.th_get_data_product_pricelist_apm()
                # rec.item_ids.with_context(no_update=True).write({'th_synchronized': True})
        return res

    def synchronized_data_of_apm_product_price_list(self):
        return self.env['product.pricelist'].search([('th_is_short_pricelist', '=', True)]).ids

    def th_get_data_product_pricelist_apm(self):
        ex_data_list_copy = False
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
                vals_item = [(0, 0, {
                                'product_tmpl_id': item.product_tmpl_id.th_e2_product_temp_id if item.product_tmpl_id else False,
                                'applied_on': item.applied_on,
                                'base': item.base,
                                'compute_price': item.compute_price,
                                'min_quantity': item.min_quantity,
                                'fixed_price': item.fixed_price,
                                'price': item.price,
                                'is_approved': True,
                                'price_discount': item.price_discount,
                                'price_round': item.price_round,
                                'price_surcharge': item.price_surcharge,
                                'price_min_margin': item.price_min_margin,
                                'date_end': item.date_end,
                                'date_start': item.date_start,
                                'price_max_margin': item.price_max_margin,
                                'percent_price': item.percent_price,
                                'pricelist_item_sambala_id': item.id,
                            }) for item in rec.item_ids]
                ex_data_list = {
                        'name': rec.name,
                        'active': rec.active,
                        # 'item_ids': vals_item,
                    }
                if not rec.th_e2_product_price_list_id:

                    ex_data_list_copy = ex_data_list.copy()
                    if rec.item_ids:
                        ex_data_list_copy['item_ids'] = vals_item
                    data_code_2e_list_id = result_apis.execute_kw(db, uid_api, password, 'product.pricelist', 'create', [ex_data_list_copy])
                    self.with_context(no_update=True).write({'th_e2_product_price_list_id': data_code_2e_list_id})
                    for i in rec.item_ids:
                        item_id = result_apis.execute_kw(db, uid_api, password, 'product.pricelist.item', 'search', [[['pricelist_item_sambala_id', '=', i.id]]], {'limit':1})
                        if item_id:
                            i.with_context(no_update=True).write({'th_e2_product_pricelist_item_id': item_id[0]})
                else:
                    result_apis.execute_kw(db, uid_api, password, 'product.pricelist', 'write',
                                                                  [[rec.th_e2_product_price_list_id],ex_data_list])
        except Exception as e:
            print(e)
            # self.env['th.log.api'].create({
            #     'state': 'error',
            #     'th_model': str(self._name),
            #     'th_description': str(e),
            #     'th_record_id': str(self.ids),
            #     'th_input_data': str(ex_data_list_copy),
            #     'th_function_call': str('th_get_data_product_pricelist_apm'),
            # })
        return True

class ProductPricelistItem(models.Model):
    _inherit = 'product.pricelist.item'

    th_e2_product_pricelist_item_id = fields.Integer("ID quy tắc giá e2",copy=False)
    th_synchronized = fields.Boolean(string='Đã đồng bộ', copy=False, default=False)
    th_is_affiliate = fields.Boolean('đồng bộ',default=False, copy=False)

    def write(self, values):
        # Add code here
        res = super(ProductPricelistItem, self).write(values)
        for rec in self:
            if rec.th_e2_product_pricelist_item_id:
                rec.th_synchronized_product_item_list(rec,update=True)
        return res

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        if res.pricelist_id.th_e2_product_price_list_id:
            res.th_synchronized_product_item_list(res, create=True)
        return res

    def unlink(self):
        for rec in self:
            if rec.th_e2_product_pricelist_item_id:
                rec.th_synchronized_product_item_list(rec, unlink=True)
        res = super().unlink()
        self.clear_caches()
        return res

    @api.constrains('product_tmpl_id')
    def _check_product_tmpl_id(self):
        for rec in self:
            exist_product = self.env['product.pricelist.item'].search([('product_tmpl_id', '=', rec.product_tmpl_id.id), ('id', '!=', rec.id), ('pricelist_id', '=', rec.pricelist_id.id) ])
            if exist_product:
                raise ValidationError("Đã tồn tại sản phẩm này trong bảng giá!")

    def th_synchronized_product_item_list(self, records, update=None, create=None,unlink=None):
        combo_list_exist = False
        server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'vmc')], limit=1,
                                                      order='id desc')
        try:
            if not server_api:
                raise ValidationError('Không tìm thấy server!')
            result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
            db = server_api.th_db_api
            uid_api = server_api.th_uid_api
            password = server_api.th_password
            for rec in records:
                combo_list_exist = {
                            'pricelist_id': rec.pricelist_id.th_e2_product_price_list_id if rec.pricelist_id else False,
                            'product_tmpl_id': rec.product_tmpl_id.th_e2_product_temp_id if rec.product_tmpl_id else False,
                            'applied_on': rec.applied_on,
                            'base': rec.base,
                            'compute_price': rec.compute_price,
                            'min_quantity': rec.min_quantity,
                            'fixed_price': rec.fixed_price,
                            'is_approved': True,
                            'price': rec.price,
                            'price_discount': rec.price_discount,
                            'price_round': rec.price_round,
                            'price_surcharge': rec.price_surcharge,
                            'price_min_margin': rec.price_min_margin,
                            'date_end': rec.date_end,
                            'date_start': rec.date_start,
                            'price_max_margin': rec.price_max_margin,
                            'percent_price': rec.percent_price,
                            'pricelist_item_sambala_id': rec.id,
                        }
                if update:
                    result_apis.execute_kw(db, uid_api, password, 'product.pricelist.item', 'write',[[rec.th_e2_product_pricelist_item_id], combo_list_exist])
                if create:
                    new_combo_id = result_apis.execute_kw(db, uid_api, password, 'product.pricelist.item', 'create',
                                           [combo_list_exist])
                    rec.write({'th_e2_product_pricelist_item_id': new_combo_id})
                if unlink:
                    result_apis.execute_kw(db, uid_api, password, 'product.pricelist.item', 'unlink',
                                           [[rec.th_e2_product_pricelist_item_id]])
        except Exception as e:
            print(e)
            # self.env['th.log.api'].create({
            #     'state': 'error',
            #     'th_model': str(self._name),
            #     'th_description': str(e),
            #     'th_record_id': str(self.ids),
            #     'th_input_data': str(combo_list_exist),
            #     'th_function_call': str('th_synchronized_product_item_list'),
            # })
