from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import formataddr


class SaleOrderCancel(models.TransientModel):
    _inherit = "sale.order.cancel"

    th_crm_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội",
                                     related="order_id.opportunity_id")
    th_apm_lead_id = fields.Many2one(comodel_name="th.apm", string="Đơn hàng",
                                     related="order_id.th_apm_id")
    th_srm_lead_id = fields.Many2one(comodel_name="th.student", string="Hồ sơ sinh viên",
                                     related="order_id.th_srm_lead_id")
