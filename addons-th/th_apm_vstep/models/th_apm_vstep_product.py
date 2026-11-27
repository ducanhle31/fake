from odoo import api, fields, models, _
import json


class ThApmVstepProduct(models.Model):
    _inherit = 'product.template'

    th_type_product_vstep = fields.Selection([
        ('test', 'Test'),
        ('course', 'Course'),
        ('combo', 'Combo'),
        ('combo_service', 'Combo Dịch vụ')
    ], string="Loại sản phẩm", tracking=True)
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

    @api.depends('th_origin_id', 'th_origin_id.is_vstep')
    def _compute_is_vstep_origin(self):
        for rec in self:
            rec.is_vstep_origin = bool(rec.th_origin_id and rec.th_origin_id.is_vstep)

    def _is_combo_service_origin(self):
        ielts_origin = self.env.ref('th_setup_parameters.th_origin_ielts', raise_if_not_found=False)
        jlpt_origin = self.env.ref('th_apm_jlpt.th_origin_jlpt', raise_if_not_found=False)
        valid_ids = {o.id for o in (ielts_origin, jlpt_origin) if o}
        return bool(self.th_origin_id and self.th_origin_id.id in valid_ids)

    @api.onchange('th_type_product_vstep')
    def _onchange_th_type_product_vstep(self):
        if self.th_type_product_vstep == 'combo_service' and not self._is_combo_service_origin():
            self.th_type_product_vstep = False
            return {
                'warning': {
                    'title': _("Không hợp lệ"),
                    'message': _("Loại sản phẩm 'Combo Dịch vụ' chỉ áp dụng cho dòng sản phẩm eJLPT và IELTS!"),
                }
            }

    @api.onchange('th_origin_id')
    def _onchange_th_origin_id_grading(self):
        self.is_vstep_origin = bool(self.th_origin_id and self.th_origin_id.is_vstep)
        if not self.is_vstep_origin and 'th_is_grading_product' in self._fields:
            self.th_is_grading_product = False
            self.th_grading_quota = 0
        if self.th_type_product_vstep == 'combo_service' and not self._is_combo_service_origin():
            self.th_type_product_vstep = False

    @api.model
    def default_get(self, field_list):
        result = super().default_get(field_list)
        if self._context.get('view_product_apm', False) and not result.get('project_id'):
            result['th_product_category_domain_1'] = json.dumps([('id', 'in', self.env['product.category'].search(
                [('th_module_ids', 'in', self.env.ref('th_setup_parameters.th_apm_module').ids)]).ids)])
        return result


    @api.constrains('th_origin_id', 'th_type_product_vstep')
    def _check_type_product_combo_service(self):
        for rec in self:
            if rec.th_type_product_vstep == 'combo_service' and not rec._is_combo_service_origin():
                raise ValidationError(_("Loại sản phẩm 'Combo Dịch vụ' chỉ áp dụng cho dòng sản phẩm eJLPT và IELTS!"))

