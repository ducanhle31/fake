import json
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    video = fields.Char(string='Link youtube', store=True)
    combo_list = fields.One2many('product.combo', 'product_template_id', string="combo List")
    preorder = fields.Datetime("Preorder")
    th_code = fields.Char(string="Mã sản phẩm", readonly=True, copy=False)
    th_e2_product_temp_id = fields.Integer("ID sản phẩm e2", copy=False)
    th_apm_company_ids = fields.Many2many('th.apm.company', string="Đơn vị")

    def _group_expand_states(self, states, domain, order):
        return [key for key, val in type(self).state.selection]

    @api.model
    def get_import_templates(self):
        res = super(ProductTemplate, self).get_import_templates()
        return [{
            'label': _('Import Template for Products'),
            'template': '/th_sync_data/static/template/Product_template.xlsx'
        }]

    @api.constrains('default_code')
    def check_duplicate_default_code(self):
        for record in self:
            default_code_search = self.env['product.template'].search([('default_code', '=', record.default_code)])
            if len(default_code_search) > 1 and record.default_code != False:
                raise ValidationError(_(f"The Internal Reference '{record.default_code}' already exists."))



class ProductCategory(models.Model):
    _inherit = 'product.category'

    display_name = fields.Char(string="Display Name")
    th_2e_id = fields.Integer(string="Mã danh múc sản phẩm 2e")
    th_code = fields.Char(string="Mã sản phẩm", readonly=True, copy=False)
    def name_get(self):
        result = []
        for record in self:
            try:
                if record.parent_id.display_name:
                    record.display_name = record.parent_id.display_name + ' / ' + record.name
                else:
                    record.display_name = record.name
                result.append((record.id, record.display_name))
            except:
                record.display_name = record.name
                result.append((record.id, record.display_name))
        return result



class ProductProduct(models.Model):
    _inherit = 'product.product'

    th_e2_product_pro_id = fields.Integer("ID biến thể sản phẩm e2", copy=False)

class ProductCombo(models.Model):
    _inherit = 'product.combo'

    th_e2_product_combo_id = fields.Integer("ID combo sản phẩm e2", copy=False)


class ProductTags(models.Model):
    _inherit = 'product.tag'

    th_2e_id = fields.Integer(string="Mã danh múc sản phẩm 2e")