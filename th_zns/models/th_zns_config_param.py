from odoo import fields, models, api

class ZnsConfigParam(models.Model):
    _name = 'th.zns.config.param'
    _description = 'ZNS Config Param'
    _rec_name = 'th_param_id'

    # Tên tham số
    th_param_id = fields.Many2one(comodel_name='th.zns.param', string='Tên tham số', store=True, required=True)
    # Bảng
    th_model_id = fields.Many2one(comodel_name='ir.model', string='Bảng', store=True, required=True, ondelete='cascade')
    # Trường
    th_field_id = fields.Many2one(comodel_name='ir.model.fields', string='Trường', store=True, required=True, ondelete='cascade')
    th_sub_field_id = fields.Many2one(comodel_name='ir.model.fields', string='Trường con', store=True)
    
    @api.depends("th_field_id")
    def _compute_is_many2one(self):
        for rec in self:
            if rec.th_field_id and rec.th_field_id.ttype == "many2one":
                rec.is_many2one = True
            else:
                rec.is_many2one = False
    is_many2one = fields.Boolean(string="Là trường Many2one", compute=_compute_is_many2one)

    @api.onchange("th_model_id")
    def _onchange_th_field(self):
        for rec in self:
            if rec.th_model_id:
                return {
                    "domain":{
                        "th_field_id":[('model_id','=',rec.th_model_id.id), ("store", "=", True)]
                    }
                }
            else:
                return {
                    "domain":{
                        "th_field_id":[]
                    }
                }

    @api.onchange("th_field_id")
    def _onchange_sub_field(self):
        for rec in self:
            if rec.th_field_id and rec.th_field_id.ttype == "many2one":
                # Lấy tên model liên quan đến trường
                relation_model = rec.th_field_id.relation
                # Tìm model theo tên model
                model = self.env["ir.model"].search(
                    [("model", "=", relation_model)], limit=1
                )
                if model:
                    return {
                        "domain": {"th_sub_field_id": [("model_id", "=", model.id), ("store", "=", True)]}
                    }
                return {
                        "domain": {"th_sub_field_id": []}
                    }

