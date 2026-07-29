from odoo import fields, models, api, _
from odoo.exceptions import ValidationError



class SRMSaleOrder(models.Model):
    _inherit = "sale.order"

    tuition_ticket_id = fields.Many2one(comodel_name='th.tuition.ticket', string='Phiếu Thu Học Phí')
    th_srm_lead_id = fields.Many2one(comodel_name="th.student", string="Hồ sơ sinh viên")
    th_refund_invoice_srm = fields.Boolean("Đơn hàng cần hoàn tiền srm", copy=False)
    th_refunded_invoice_srm = fields.Boolean("Đơn hàng đã hoàn tiền srm", copy=False)
    th_srm_major = fields.Many2one(string='Ngành đăng ký', related='th_srm_lead_id.th_major_id', store=True)
    th_srm_school = fields.Many2one(string='Trường học', related='th_srm_lead_id.th_origin_id', store=True)
    th_srm_class = fields.Char(string='Khóa', related='th_srm_lead_id.th_class', store=True)
    th_srm_specialization_class = fields.Char(string='Lớp chuyên ngành',
                                              related='th_srm_lead_id.th_specialization_class', store=True)
    th_expiration_date_of_ticket = fields.Date('Ngày hết hạn', related='tuition_ticket_id.th_care_schedule_date_to')
    th_responsibly = fields.Many2one(string='Người chăm sóc', related='tuition_ticket_id.th_user_id', store=True)
    th_semester = fields.Char('Kỳ học', related='tuition_ticket_id.th_semester')
    th_student_code = fields.Char('Mã sinh viên (Trường)', related='th_srm_lead_id.th_student_code', tracking=True)
    th_identifier_code = fields.Char('Mã định danh', related="tuition_ticket_id.th_identifier_code", tracking=True)
    th_invoice_code = fields.Char(string='Mã hóa đơn', related='invoice_ids.name')
    th_crm_lead_name_srm = fields.Char(string="Mã cơ hội", compute="_compute_th_crm_lead_name_srm", store=True)
    th_tuition_completion_date_srm = fields.Date(string="Ngày hoàn thành học phí",
                                                 compute="_compute_th_tuition_completion_date_srm", store=True)
    th_fee_period_type = fields.Selection(
        selection=[
            ('hp', 'SRM.HP'),
            ('hpbsqt', 'SRM.HPBSQT'),
            ('hptt', 'SRM.HPTT'),
            ('hphl', 'SRM.HPHL'),
            ('lpmm', 'SRM.LPMM'),
            ('lptl', 'SRM.LPTL'),
            ('hpqp', 'SRM.HPQP'),
        ],
        related='tuition_ticket_id.th_fee_period_type',
        string='Loại đợt thu', store=True,
    )



    @api.depends('th_srm_lead_id')
    def _compute_th_crm_lead_name_srm(self):
        for rec in self:
            rec.th_crm_lead_name_srm = False
            if rec.th_srm_lead_id:
                rec.th_crm_lead_name_srm = rec.th_srm_lead_id.th_opportunity_code_crm

    def action_show_popup_refund_srm(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_srm.action_view_popup_refund_th_invoice_srm")
        action['context'] = {'default_order_id': self.id}
        return action

    @api.model_create_multi
    def create(self, vals_list):
        res = super(SRMSaleOrder, self).create(vals_list)
        if res.tuition_ticket_id:
            for rec in res:
                rec.action_confirm()
                # invoice = rec.sudo()._create_invoices(rec)
        return res

    def action_view_tuition_ticket_from_sale_order(self):
        self.ensure_one()
        return {
            'name': 'Phiếu Chăm Sóc Học Phí',
            'view_mode': 'form',
            'res_model': 'th.tuition.ticket',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'res_id': self.tuition_ticket_id.id,
        }

    @api.depends('invoice_ids.th_final_payment_date')
    def _compute_th_tuition_completion_date_srm(self):
        for rec in self:
            if rec.th_sale_order == 'srm' and len(rec.invoice_ids) == 1:
                rec.th_tuition_completion_date_srm = rec.invoice_ids.th_final_payment_date
