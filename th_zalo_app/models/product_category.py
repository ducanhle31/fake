# from odoo import api, fields, models, _
#
#
# class ProductCategory(models.Model):
#     _inherit = 'product.category'
#     th_zalo_app_banner = fields.Text('Thông tin zalo app')
#     def th_get_product_category_tree(self, category, level=0):
#         category_data = []
#         for sub_category in category.child_id:
#             print(f"Category ID: {sub_category.id}, th_zalo_app_banner: {sub_category.th_zalo_app_banner}")
#             child_data = self.th_get_product_category_tree(sub_category, level + 1)
#             category_data.append({
#                 'id': sub_category.id,
#                 'name': sub_category.name,
#                 'parent_id': sub_category.parent_id.id if sub_category.parent_id else False,
#                 'complete_name': f"{sub_category.complete_name}" if level else sub_category.name,
#                 'categories_child': child_data,
#                 'th_zalo_app_banner': sub_category.th_zalo_app_banner,
#             })
#         return category_data
#
#     def th_get_all_product_group_list(self):
#         try:
#             apm_id = self.env.ref('th_setup_parameters.th_apm_module').ids
#             root_categories = self.env['product.category'].sudo().search(
#                 [('parent_id', '=', False), ('th_module_ids', 'in', apm_id)])
#             categories = []
#             for rec in root_categories:
#                 print(f"Category ID: {rec.id}, th_zalo_app_banner: {rec.th_zalo_app_banner}")
#                 categories.append({
#                     'id': rec.id,
#                     'name': rec.name,
#                     'parent_id': rec.parent_id.id if rec.parent_id else False,
#                     'complete_name': rec.complete_name,
#                     'th_zalo_app_banner': rec.th_zalo_app_banner,
#                     'categories_child': self.th_get_product_category_tree(rec) if rec.child_id else [],
#                 })
#
#             # categories = json.dumps(categories)
#             return categories
#         except Exception as e:
#             print(e)
#             return False
#


from odoo import api, fields, models, _

class ProductCategory(models.Model):
    _inherit = 'product.category'

    th_zalo_app_banner = fields.Text('Thông tin zalo app')

    def th_get_product_category_tree(self, category, level=0):
        category_data = []
        for sub_category in category.child_id:

            child_data = self.th_get_product_category_tree(sub_category, level + 1)
            category_data.append({
                'id': sub_category.id,
                'name': sub_category.name,
                'parent_id': sub_category.parent_id.id if sub_category.parent_id else False,
                'complete_name': f"{sub_category.complete_name}" if level else sub_category.name,
                'categories_child': child_data,
                'th_zalo_app_banner': sub_category.th_zalo_app_banner,
            })
        return category_data

    def th_get_all_product_group_list(self):
        try:
            apm_id = self.env.ref('th_setup_parameters.th_apm_module').ids
            root_categories = self.env['product.category'].sudo().search(
                [('parent_id', '=', False), ('th_module_ids', 'in', apm_id)])
            categories = []
            for rec in root_categories:

                categories.append({
                    'id': rec.id,
                    'name': rec.name,
                    'parent_id': rec.parent_id.id if rec.parent_id else False,
                    'complete_name': rec.complete_name,
                    'th_zalo_app_banner': rec.th_zalo_app_banner,
                    'categories_child': self.th_get_product_category_tree(rec) if rec.child_id else [],
                })

            return categories
        except Exception as e:
            print(e)
            return False

    @api.model
    def th_update_category_info(self, category_id, th_zalo_app_info):
        try:
            category = self.browse(category_id)
            if category:
                category.write({'th_zalo_app_banner': th_zalo_app_info})
                return True
            else:
                return False
        except Exception as e:
            print(e)
            return False
