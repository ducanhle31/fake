from odoo import fields, models, api
import json


class AccountMove(models.Model):
    _inherit = "account.move"

    th_crm_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội")
    th_crm_major_id = fields.Many2one(string='Ngành đăng ký', related='th_crm_lead_id.th_major_id', readonly=False, tracking=True)
    th_domain_crm_major = fields.Char(compute="_compute_crm_major_id_domain")
    th_crm_school = fields.Many2one(string='Trường học', related='th_crm_lead_id.th_origin_id', store=True)
    th_admissions_station_id = fields.Many2one(string='Trạm tuyển sinh', related='th_crm_lead_id.th_admissions_station_id')
    th_admissions_region_id = fields.Many2one(string='Vùng tuyển sinh', related='th_crm_lead_id.th_admissions_region_id')
    th_place_of_birth_id = fields.Many2one(string='Nơi sinh', related='th_crm_lead_id.th_place_of_birth_id', readonly=False, tracking=True)
    th_graduation_system_crm_id = fields.Many2one(string='Đối tượng', related='th_crm_lead_id.th_graduation_system_id', readonly=False, tracking=True)
    th_responsibly_crm = fields.Many2one(string="Nhân sự thực hiện", related='th_crm_lead_id.user_id')
    th_crm_source_group_id = fields.Many2one(string="Nhóm nguồn", related="th_crm_lead_id.th_source_group_id", store=True)
    th_crm_ownership_id = fields.Many2one(string="Đơn vị sở hữu", related="th_crm_lead_id.th_ownership_id", store=True)
    th_crm_partner_referred_id = fields.Many2one(string="Người giới thiệu", related="th_crm_lead_id.th_partner_referred_id", store=True)
    # th_profile_status = fields.Selection(string="Tình trạng hồ sơ", related="th_crm_lead_id.th_student_profile_id.th_profile_status", store=True)
    th_crm_lead_name = fields.Char(string="Mã cơ hội CRM", compute="_compute_th_crm_lead_name", store=True)
    th_recheck_reason = fields.Many2one('th.recheck.reason',string="Lý do xét lại", readonly=True)
    th_admission_status = fields.Selection(string='Trạng thái xét tuyển',
                                           related="th_crm_lead_id.th_admission_status", store=True)

    @api.depends('th_crm_school')
    def _compute_crm_major_id_domain(self):
        for rec in self:
            domain = []
            if rec.th_crm_school:
                th_origin = self.env['th.university.major'].search([('th_origin_id', '=', rec.th_crm_school.id)]).mapped(
                    'th_major_id').ids
                domain.append(('id', 'in', th_origin))
            rec.th_domain_crm_major = json.dumps(domain)

    @api.depends('th_crm_lead_id')
    def _compute_th_crm_lead_name(self):
        for rec in self:
            rec.th_crm_lead_name = False
            if rec.th_crm_lead_id:
                rec.th_crm_lead_name = rec.th_crm_lead_id.name.split(']')[0].strip('[')

    def js_assign_outstanding_line(self, line_id):
        res = super(AccountMove, self).js_assign_outstanding_line(line_id)
        auto_next_level = self.th_crm_lead_id.th_auto_next_level()
        if auto_next_level:
            self.th_crm_lead_id.stage_id = auto_next_level.th_crm_level.id
        return res

    def js_remove_outstanding_partial(self, partial_id):
        move_id = self.env['account.partial.reconcile'].browse(partial_id).debit_move_id.move_id
        res = super(AccountMove, self).js_remove_outstanding_partial(partial_id)
        auto_next_level = move_id.th_crm_lead_id.th_auto_next_level()
        if auto_next_level:
            move_id.th_crm_lead_id.stage_id = auto_next_level.th_crm_level.id
        return res


    @api.model_create_multi
    def create(self, vals_list):
        res = super(AccountMove, self).create(vals_list)
        # Nếu context có 'account_move_from_srm' thì return luôn
        if self._context.get('account_move_from_srm', False):
            return res
        res = res.sudo()
        for rec in res:
            sale_order_id = self.env['sale.order'].search([('invoice_ids', 'in', rec.ids)], limit=1)
            if sale_order_id.opportunity_id:
                rec.th_crm_lead_id = sale_order_id.opportunity_id.id
                sale_order_id.opportunity_id.th_is_refunded_tuition = False
                rec.th_account_move = 'crm'
                # Nếu là hóa đơn thu thì xác nhận hóa đơn và log note
                if rec.move_type == 'out_invoice':
                    rec.sudo().action_post()
                    msg = ("Đã tạo hóa đơn thu với mã <b>%s</b>" % rec.name)
                    rec.th_crm_lead_id.message_post(body=msg)
            if sale_order_id.th_recheck_reason:
                rec.th_recheck_reason = sale_order_id.th_recheck_reason
            auto_next_level = rec.th_crm_lead_id.th_auto_next_level()
            if rec.th_crm_lead_id and auto_next_level:
                rec.th_crm_lead_id.stage_id = auto_next_level.th_crm_level.id
        return res

    def _compute_payment_state(self):
        super(AccountMove, self)._compute_payment_state()
        if not self._context.get('account_move_from_srm', False):
            for invoice in self:
                if invoice.sudo().th_crm_lead_id and invoice.sudo().th_crm_lead_id.th_auto_next_level() and invoice.move_type != 'entry':
                    invoice.th_crm_lead_id.stage_id = invoice.th_crm_lead_id.th_auto_next_level().th_crm_level.id

    # Override hàm compute trạng thái thu chi
    def _compute_th_payment_status(self):
        res = super(AccountMove, self)._compute_th_payment_status()
        for move in self:
            if move.state == 'posted':
                # Logic xử lý với hóa đơn gắn với CRM
                auto_next_level = move.th_crm_lead_id.th_auto_next_level()
                if move.th_crm_lead_id and auto_next_level:
                    sale_order_id = self.env['sale.order'].search([('invoice_ids', 'in', move.ids)], limit=1)
                    move.th_crm_lead_id.stage_id = auto_next_level.th_crm_level.id
                    if move.reversed_entry_id:
                        for rec in sale_order_id.invoice_ids:
                            if not rec.reversed_entry_id:
                                rec.is_refund_invoice = True
                            else:
                                rec.is_refund_invoice_date = fields.Date.today()
                        sale_order_id.opportunity_id.th_is_refunded_tuition = True
                        sale_order_id.th_is_refund_tuition = False
                        if sale_order_id.opportunity_id:
                            sale_order_id.opportunity_id.stage_id = sale_order_id.opportunity_id.th_auto_next_level().th_crm_level.id
                        move.th_is_refunded_tuition = True
                        move.th_crm_lead_id.th_is_refunded_tuition = True
                        msg = ("Đơn hàng cơ hội đã được hoàn học phí!")
                        move.th_crm_lead_id.message_post(body=msg)
        return res
