from odoo.exceptions import UserError

from odoo import fields, models, api

class ProductCategory(models.Model):
    _name = "product.category"
    _inherit = ["product.category", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'parent_id': rec.parent_id.id if rec.parent_id else False,
            'th_module_ids': rec.th_module_ids.ids if rec.th_module_ids else False,
            'th_origin_ids': rec.th_origin_ids.ids if rec.th_origin_ids else False
        }
        data_send = data.copy()
        data_send.update({
            'parent_id': self.sudo()._find_external_id(th_internal_id=rec.parent_id.id,
                                                       th_model_name='product.category') if rec.parent_id else False,
            'th_module_ids': self.sudo()._find_external_id(th_internal_ids=rec.th_module_ids.ids,
                                                           th_model_name='therp.module') if rec.th_module_ids else False,
            'th_origin_ids': self.sudo()._find_external_id(th_internal_ids=rec.th_origin_ids.ids,
                                                           th_model_name='th.origin') if rec.th_origin_ids else False,
        })
        return data, data_send

    @api.model
    def th_trigger_product_category(self, records, action):
        for rec in records:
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

class ProductTemplate(models.Model):
    _name = "product.template"
    _inherit = ["product.template", "th.intermediate.table"]

    def get_data_sync(self, rec):
        data = {
            'name': rec.name if rec.name else False,
            'detailed_type': rec.detailed_type if rec.detailed_type else False,
            'type': rec.type if rec.type else False,
            'default_code': rec.default_code if rec.default_code else False,
            'description': rec.description if rec.description else False,
            'list_price': rec.list_price if rec.list_price else False,
            'sale_ok': rec.sale_ok if rec.sale_ok else False,
            'purchase_ok': rec.purchase_ok if rec.purchase_ok else False,
            'categ_id': rec.categ_id.id if rec.categ_id else False,
            'th_product_product_samp_ids': rec.product_variant_ids.ids or [],
        }
        data_send = data.copy()
        data_send.update({
            'categ_id': self.sudo()._find_external_id(th_internal_id=rec.categ_id.id,
                                                      th_model_name='product.category') if rec.categ_id else False,
            # 'th_product_product_ids': self.sudo()._find_external_id(th_internal_ids=rec.product_variant_ids.ids,
            #                                                             th_model_name='product.product') if rec.product_variant_ids else False
        })
        return data, data_send

    @api.model
    def th_trigger_product_template(self, records, action):
        print("Create_or_Write Trigger for Product: ", records)
        for rec in records:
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
