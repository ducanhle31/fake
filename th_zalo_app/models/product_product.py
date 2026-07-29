from odoo import api, fields, models, _


class ProductProduct(models.Model):
    _inherit = 'product.product'

    th_zalo_app_info = fields.Text('Thông tin zalo app')

    def th_get_all_product(self):
        try:
            apm_id = self.env.ref('th_setup_parameters.th_apm_module').ids
            category_apm = self.env['product.category'].sudo().search([('th_module_ids', 'in', apm_id)])
            product = self.env['product.product'].sudo().search([('categ_id', 'in', category_apm.ids)])
            data = [{
                'id': rec.id,
                'name': rec.name,
                'sale_ok': rec.sale_ok,
                'description': rec.description,
                'list_price': rec.list_price,
                'categ_id': rec.categ_id.id,
                'th_zalo_app_info': rec.th_zalo_app_info,
            } for rec in product]
            # data = json.dumps(data)
            return data
        except Exception as e:
            print(e)
            return False

        def update_multiple_products(self, products):
            try:
                for product_data in products:
                    product_id = product_data[0][0]
                    th_zalo_app_info = product_data[1]['th_zalo_app_info']
                    product = self.browse(product_id)
                    if product.exists():
                        product.write({'th_zalo_app_info': th_zalo_app_info})
                return True
            except Exception as e:
                # Print error message instead of using logger
                print(f"Error updating products: {e}")
                return False
