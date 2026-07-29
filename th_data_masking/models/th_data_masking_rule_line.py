from odoo import api, fields, models, _


class DataMaskingRuleLine(models.Model):
    _name = "th.data.masking.rule.line"
    _description = "Data Masking Rule Line"

    name = fields.Char(string='Tên', compute='_compute_name', store=True)
    th_data_masking_rule_id = fields.Many2one('th.data.masking.rule', string='Quy tắc Mask', required=True, ondelete='cascade')
    th_is_unique = fields.Boolean(
        string='Là unique',
        help="Nếu được chọn, chiến lược này sẽ đảm bảo rằng giá trị đã mask là duy nhất trong trường"
    )
    field_id = fields.Many2one('ir.model.fields', string='Trường', required=True, ondelete='cascade',
                              domain="[('model_id', '=', model_id)]")
    field_name = fields.Char(related='field_id.name', string='Tên Trường', store=True)
    field_type = fields.Selection(related='field_id.ttype', string='Loại Trường', store=True)
    model_id = fields.Many2one(related='th_data_masking_rule_id.model_id', string='Model', store=True)
    th_strategy_id = fields.Many2one('th.data.masking.strategy', string='Kỹ thuật mask', required=True, ondelete='restrict')
    th_strategy_name = fields.Char(related='th_strategy_id.name', string='Tên Kỹ thuật', store=True)
    
    
    _sql_constraints = [
        ('rule_field_unique', 'unique(th_data_masking_rule_id, field_id)', 'Trường này đã có quy tắc mask trong rule!')
    ]
    
    @api.depends('field_id.field_description', 'th_strategy_id.name')
    def _compute_name(self):
        for line in self:
            if line.field_id and line.th_strategy_id:
                line.name = f"{line.field_id.field_description} - {line.th_strategy_id.name}"
            elif line.field_id:
                line.name = line.field_id.field_description
            else:
                line.name = _("Dòng mới")