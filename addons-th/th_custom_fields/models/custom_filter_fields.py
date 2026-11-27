from odoo import fields, models, api

FIELDS_TYPES = ['boolean', 'char', 'date', 'datetime', 'float', 'integer', 'html', 'many2many', 'many2one', 'monetary', 'one2many', 'text', 'selection']
class CustomFilterFields(models.Model):
    _name = "custom.filter.fields"
    _description = "Custom fields show in filter"

    def _field_ids_domain(self):
        # if not self:
        #     return
        # domain = [('model_id', '=', self.model_id.id)]
        domain = "[('model_id', '=', model_id)]"
        # if 'model' in self.model_id
        if self:
            model = self.model_id.model
            model_fields = self.env[model].fields_get()
            model_fields_name = [field_name for field_name, field_value in model_fields.items() if field_value['searchable'] and field_value['type'] in FIELDS_TYPES]
            domain = f"[('model_id', '=', model_id), ('name', 'in', { model_fields_name })]"
        return domain

    name = fields.Char(string="Name", compute="_compute_name", readonly=False, store=True, required=True)
    model_id = fields.Many2one(comodel_name="ir.model", string="Model", required=True, ondelete='cascade')
    field_ids = fields.Many2many(comodel_name='ir.model.fields', string='Fields', domain="[('model_id', '=', model_id)]")
    is_apply = fields.Boolean(string="Apply", default=True)

    _sql_constraints = [
        ('model_id_uniq', 'unique(model_id)', "This model has been set up before, please choose another model"),
    ]

    @api.depends('model_id')
    def _compute_name(self):
        for rec in self:
            if not rec.name:
                rec.name = rec.model_id.name

    @api.onchange('model_id')
    def onchange_model_id(self):
        self.field_ids = False

    def get_fields_name(self, model):
        fields_name = []
        rec = self.sudo().search([('model_id', '=', model), ('is_apply', '=', True)])
        if rec:
            for field_rec in rec.field_ids:
                fields_name.append(field_rec.name)
        return fields_name
