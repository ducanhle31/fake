from odoo import fields, models, api, _
from odoo.exceptions import ValidationError

class ThStudentSRM(models.Model):
    _inherit = "th.student"

    th_crm_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội CRM")
    th_admissions_station_id = fields.Many2one(string="Trạm tuyển sinh",
                                               related='th_crm_lead_id.th_admissions_station_id', store=True)

    def action_tuition_withdrawal_CRM(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_crm.action_view_popup_refund_th_invoice")
        action['context'] = {'default_order_id': self.th_crm_lead_id.order_ids.id,
                             'refund_from_srm': True}
        return action
