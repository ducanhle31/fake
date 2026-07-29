from odoo import api, fields, models, _
import json


class ThApmVstepProduct(models.Model):
    _inherit = 'product.template'

    th_type_product_vstep = fields.Selection([('test', 'Test'), ('course', 'Course'), ('combo', 'Combo')],
                                             string="Loại sản phẩm",
                                             tracking=True)
    th_slot_vstep_ids = fields.One2many(
        'th.slot.vstep', 'th_product_template_id', string="Slot Vstep liên kết"
    )
    th_stage_vstep_ids = fields.One2many(
        'th.vstep.stage', 'th_product_templ_id', string="Stage Vstep liên kết"
    )

    is_vstep_origin = fields.Boolean(compute='_compute_is_vstep_origin', string='Là sản phẩm vstep')
    th_introductory_courses_ids = fields.Many2many(
        'product.template',
        'introductory_courses_rel',
        'product_id',
        'intro_course_id',
        string='Khóa học nhập môn'
    )
    th_study_time = fields.Integer( string='Thời gian học')

    @api.depends('th_origin_id')
    def _compute_is_vstep_origin(self):
        vstep_id = self.env.ref('th_setup_parameters.th_origin_vstep').id
        ielts_origin = self.env.ref('th_setup_parameters.th_origin_ielts').id
        hsk_origin = self.env.ref('th_setup_parameters.th_origin_hsk').id
        jlpt_origin = self.env.ref('th_apm_jlpt.th_origin_jlpt').id
        for rec in self:
            rec.is_vstep_origin = rec.th_origin_id.id == vstep_id or rec.th_origin_id.id == ielts_origin or rec.th_origin_id.id == hsk_origin or rec.th_origin_id.id == jlpt_origin

    @api.model
    def default_get(self, field_list):
        result = super().default_get(field_list)
        if self._context.get('view_product_apm', False) and not result.get('project_id'):
            result['th_product_category_domain_1'] = json.dumps([('id', 'in', self.env['product.category'].search(
                [('th_module_ids', 'in', self.env.ref('th_setup_parameters.th_apm_module').ids)]).ids)])
        return result
