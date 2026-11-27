import json
from odoo import api, fields, models, _, Command
from odoo.exceptions import ValidationError

from odoo import models, api, fields, _
from markupsafe import Markup

from odoo.tools.populate import compute


class ThVstepSlot(models.Model):
    _name = "th.slot.vstep"
    _description = "Th Slot Vstep"
    _rec_name = "display_name"

    name = fields.Char('Name')
    sequence = fields.Integer(default=1, required=True, help="Order of tax lines application.")
    th_product_template_id = fields.Many2one('product.template', "Product Template")
    th_product_vstep_ids = fields.Many2many('product.template', 'th_vstep_slot_products_rel', 'thc_slot_vstep_id',
                                            'th_product_template_id', "Sản phẩm")
    display_name = fields.Char("Tên hiển thị", compute='_compute_display_name', store=True)

    @api.depends('name', 'th_product_template_id')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f'{rec.th_product_template_id.name}/{rec.name}' if rec.th_product_template_id and rec.name else ''

    def _format_message(self, records):
        message = ''
        for op, _, prod_id in records:
            product = self.env['product.template'].browse(prod_id)
            if op == 3:
                message += f"<p>-Xóa khóa học '{product.display_name}' khỏi {self.name}</p>"
            elif op == 4:
                message += f"<p>-Thêm khóa học '{product.display_name}' vào {self.name}</p>"
        return message

    @api.model_create_multi
    def create(self, vals_list):
        recs = super().create(vals_list)
        for rec, vals in zip(recs, vals_list):
            if vals.get('th_product_vstep_ids'):
                message = rec._format_message(vals['th_product_vstep_ids'])
                if message:
                    rec.th_product_template_id.message_post(body=Markup(message))
        return recs

    def write(self, vals):
        res = super().write(vals)
        if vals.get('th_product_vstep_ids'):
            for rec in self:
                message = rec._format_message(vals['th_product_vstep_ids'])
                if message:
                    rec.th_product_template_id.message_post(body=Markup(message))
        return res

    def unlink(self):
        for rec in self:
            courses = ', '.join(rec.th_product_vstep_ids.mapped('display_name'))
            body = f"-Đã xoá {rec.name} và các khoá học: {courses}" if courses else f"-Đã xoá {rec.name}"
            rec.th_product_template_id.message_post(body=body)
        return super().unlink()


class ThcVstepStage(models.Model):
    _name = "th.vstep.stage"
    _description = "Th Stage"

    name = fields.Char("Tên")
    sequence = fields.Integer(required=True, default=1,
                              help="The sequence field is used to define order in which the tax lines are applied.")
    th_product_templ_id = fields.Many2one("product.template", "Sản phẩm")
    th_slot_ids = fields.Many2many("th.slot.vstep", 'vsteps_stage_slot_rel', 'th_stage_id', 'th_slot_id',
                                   string="Slots")
    th_domain_slot_ids = fields.Char(string="domain Slot", compute='_compute_th_domain_slot')

    @api.depends("th_slot_ids")
    def _compute_th_domain_slot(self):
        domain = []
        for rec in self:
            product_id = rec.th_product_templ_id.id if rec.th_product_templ_id and not rec.th_product_templ_id._origin.id else rec.th_product_templ_id._origin.id
            if product_id :
                domain = [("th_product_template_id", "=", product_id)]
            else:
                domain = [("id", "=", 0)]
            rec.th_domain_slot_ids = json.dumps(domain)



    @api.constrains('th_slot_ids')
    def constrains_stage_ids(self):
        for record in self:
            if record.th_slot_ids:
                for slot_id in record.th_slot_ids:
                    if slot_id.id not in record.th_product_templ_id.th_slot_vstep_ids.ids:
                        raise ValidationError(_(f"Slot {slot_id.display_name} không thuộc combo này!"))
