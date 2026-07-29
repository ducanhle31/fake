from odoo import api, fields
from odoo.models import BaseModel

class Pricelist(BaseModel):
    _name = "product.pricelist"
    _inherit = ["product.pricelist", "th.intermediate.table"]

    def get_data_sync(self, rec, trigger_many2one=False):

        data = {
            'name': rec.name if rec.name else False,
        }
        data_send = data.copy()
        data['items'] = []
        data_send['items'] = []
        mapping_pricelist = self.sudo()._find_mapping_id(th_internal_id=rec.id,
                                                         th_model_name='product.pricelist', th_system='b2b')
        if not mapping_pricelist or not mapping_pricelist.th_external_id:
            for item in rec.item_ids:
                th_data_item, th_data_item_send = item.get_data_sync(item)
                data['items'].append(th_data_item)
                data_send['items'].append(th_data_item_send)
        elif trigger_many2one:
            return None, None
        return data, data_send

    @api.model
    def th_trigger_product_pricelist(self, records, action, trigger_many2one=False):
        for rec in records:
            if rec.th_is_affiliate:
                th_data, th_data_send = self.get_data_sync(rec, trigger_many2one)
                if not th_data:
                    return
                val = {
                    'name': rec.name,
                    'th_type_sync': 'ontime',
                    'th_internal_id': rec.id,
                    'th_data': th_data,
                    'th_system': 'b2b',
                }
                if action == 'create_or_update':
                    val['th_data_send'] = th_data_send
                    self.sudo().th_func_create_or_update(val)
                elif action == 'delete':
                    self.sudo().th_func_delete(val)

class PricelistItem(BaseModel):
    _name = "product.pricelist.item"
    _inherit = ["product.pricelist.item", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'pricelist_id': rec.pricelist_id.id if rec.pricelist_id else False,
            'compute_price': rec.compute_price,
            'date_start': rec.date_start.isoformat() if rec.date_start else False,
            'date_end': rec.date_end.isoformat() if rec.date_end else False,
            'min_quantity': rec.min_quantity,
            'applied_on': rec.applied_on,
            'product_tmpl_id': rec.product_tmpl_id.id if rec.product_tmpl_id else False,
            'categ_id': rec.categ_id.id if rec.categ_id else False,

            'fixed_price': rec.fixed_price,
            'percent_price': rec.percent_price,
            'base': rec.base,
            'price_discount': rec.price_discount,
            'price_surcharge': rec.price_surcharge,
            'price_round': rec.price_round,
            'price_min_margin': rec.price_min_margin,
            'price_max_margin': rec.price_max_margin,
        }

        data_send = data.copy()
        data_send.update({
            'pricelist_id': self.sudo()._find_external_id(th_internal_id=rec.pricelist_id.id, th_model_name='product.pricelist') if rec.pricelist_id else False,
            'product_tmpl_id': self.sudo()._find_external_id(th_internal_id=rec.product_tmpl_id.id, th_model_name='product.template') if rec.product_tmpl_id else False,
            'categ_id': self.sudo()._find_external_id(th_internal_id=rec.categ_id.id, th_model_name='product.category') if rec.categ_id else False,
        })
        return data, data_send


    @api.model
    def th_trigger_product_pricelist_item(self, records, action):
        for rec in records:
            if rec.th_is_affiliate:
                mapping_pricelist = self.sudo()._find_mapping_id(th_internal_id=rec.pricelist_id.id, th_model_name='product.pricelist', th_system='b2b')
                if not mapping_pricelist or not mapping_pricelist.th_external_id:
                    continue

                th_data, th_data_send = self.get_data_sync(rec)
                val = {
                    'name': rec.name,
                    'th_type_sync': 'ontime',
                    'th_internal_id': rec.id,
                    'th_data': th_data,
                    'th_system': 'b2b',
                }
                if action == 'create_or_update':
                    val['th_data_send'] = th_data_send
                    self.sudo().th_func_create_or_update(val)
                elif action == 'delete':
                    self.sudo().th_func_delete(val)