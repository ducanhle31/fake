from odoo import models, fields, api
import json


class AccountMove(models.Model):
    _inherit = 'account.move'

    tuition_period_id = fields.Many2one('th.tuition.period', string='Đợt Thu Học Phí')
    th_srm_lead_id = fields.Many2one(comodel_name="th.student", string="Hồ sơ sinh viên")
    # đang bị nhầm major thành trường và school thành ngành, ai làm sau lưu ý giúp em ạ
    th_srm_major = fields.Many2one('th.origin', string='Trường')
    th_srm_school = fields.Many2one('th.major', string='Ngành', readonly=False, tracking=True)
    th_domain_srm_major = fields.Char(compute="_compute_srm_major_id_domain")
    th_semester = fields.Char(string='Kỳ học')
    th_srm_class = fields.Char(string='Khóa', related='th_srm_lead_id.th_class', store=True)
    th_student_code = fields.Char('Mã sinh viên (Trường)', tracking=True)
    th_identifier_code = fields.Char('Mã định danh', tracking=True)
    th_responsibly_srm = fields.Many2one(comodel_name='res.users',string="Nhân viên kinh doanh",compute='_compute_responsibly_srm')
    th_srm_source_group_id = fields.Many2one(related="th_srm_lead_id.th_source_group_id", string="Nhóm nguồn")
    th_srm_owner_id = fields.Many2one(related="th_srm_lead_id.th_owner_id", string='Đơn vị sở hữu')
    th_srm_place_of_birth_id = fields.Many2one(string="Nơi sinh", related='th_srm_lead_id.th_place_of_birth_id', readonly=False, tracking=True)
    th_srm_graduation_system_id = fields.Many2one(related='th_srm_lead_id.th_graduation_system_id', string="Đối tượng", readonly=False, tracking=True)
    th_expiration_date_of_ticket = fields.Date('Ngày hết hạn', compute='_compute_expiration_date_of_ticket')
    th_crm_code_srm = fields.Char(string="Mã cơ hội CRM(từ SRM)", compute='_compute_th_crm_code_srm', store=True)
    th_specialization_class = fields.Char(string="Lớp chuyên ngành", related='th_srm_lead_id.th_specialization_class')

    @api.depends('th_srm_lead_id')
    def _compute_th_crm_code_srm(self):
        for rec in self:
            rec.th_crm_code_srm = False
            if rec.th_srm_lead_id:
                rec.th_crm_code_srm = rec.th_srm_lead_id.th_opportunity_code_crm

    @api.depends('th_srm_major')
    def _compute_srm_major_id_domain(self):
        for rec in self:
            domain = []
            if rec.th_srm_major:
                th_origin = self.env['th.university.major'].search(
                    [('th_origin_id', '=', rec.th_srm_major.id)]).mapped(
                    'th_major_id').ids
                domain.append(('id', 'in', th_origin))
            rec.th_domain_srm_major = json.dumps(domain)

    @api.model_create_multi
    def create(self, vals_list):
        if self._context.get('account_move_from_srm', False):
            if self._context.get('sale_order_id', False):
                sale_order_id = self.env['sale.order'].sudo().browse(self._context.get('sale_order_id'))
                vals_list[0].update({
                    'th_srm_lead_id': sale_order_id.th_srm_lead_id.id,
                    'th_semester': sale_order_id.th_semester,
                    'th_srm_major': sale_order_id.th_srm_school.id if sale_order_id.th_srm_school else False,
                    'th_srm_school': sale_order_id.th_srm_major.id if sale_order_id.th_srm_major else False,
                    'th_student_code': sale_order_id.th_student_code,
                    'th_identifier_code': sale_order_id.th_identifier_code,
                    'th_invoice_birthday': sale_order_id.th_customer_birthday,
                    'th_account_move': 'srm'
                })
            res = super(AccountMove, self).create(vals_list)

            for rec in res:
                rec = rec.sudo()
                if not rec.th_srm_lead_id and not rec.th_account_move:
                    rec.write({
                        'th_srm_lead_id': sale_order_id.th_srm_lead_id.id,
                        'th_semester': sale_order_id.th_semester,
                        'th_srm_major': sale_order_id.th_srm_school.id if sale_order_id.th_srm_school else False,
                        'th_srm_school': sale_order_id.th_srm_major.id if sale_order_id.th_srm_major else False,
                        'th_student_code': sale_order_id.th_student_code,
                        'th_identifier_code': sale_order_id.th_identifier_code,
                        'th_invoice_birthday': sale_order_id.th_customer_birthday,
                        'th_account_move': 'srm'
                    })

                # if rec.move_type == 'out_invoice':
                #     msg = ("Đã tạo hóa đơn thu với mã <b>%s</b>" % rec.name)
                #     rec.th_srm_lead_id.message_post(body=msg)
                #     if rec.invoice_line_ids and \
                #             rec.invoice_line_ids.sale_line_ids and \
                #             rec.invoice_line_ids.sale_line_ids.order_id and \
                #             rec.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id:
                #         rec.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id.message_post(body=msg)
        else:
            res = super(AccountMove, self).create(vals_list)
        return res

    def _compute_responsibly_srm(self):
        for rec in self:
            self.th_responsibly_srm = False
            sale_order_id = self.env['sale.order'].search([('invoice_ids', 'in', rec.ids)], limit=1)
            if sale_order_id:
                self.th_responsibly_srm = sale_order_id.th_responsibly.id

    def action_post(self):
        res = super(AccountMove, self).action_post()
        for rec in self:
            if rec.th_account_move == 'srm' and rec.move_type == 'out_invoice':
                msg = ("Đã tạo hóa đơn thu với mã <b>%s</b>" % rec.name)
                rec.th_srm_lead_id.message_post(body=msg)
                if rec.invoice_line_ids and \
                        rec.invoice_line_ids.sale_line_ids and \
                        rec.invoice_line_ids.sale_line_ids.order_id and \
                        rec.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id:
                    rec.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id.message_post(body=msg)
        return res

    def _compute_expiration_date_of_ticket(self):
        for rec in self:
            if rec.invoice_line_ids and rec.invoice_line_ids.sale_line_ids:
                if len(rec.invoice_line_ids) == 1 and len(rec.invoice_line_ids.sale_line_ids) == 1:
                    rec.th_expiration_date_of_ticket = self.invoice_line_ids.sale_line_ids.order_id.th_expiration_date_of_ticket
                else:
                    rec.th_expiration_date_of_ticket = False
            else:
                rec.th_expiration_date_of_ticket = False

    # Override hàm compute trạng thái thu chi
    def _compute_th_payment_status(self):
        res = super(AccountMove, self)._compute_th_payment_status()
        for move in self:
            if move.state == 'posted':
                # Logic xử lý với hóa đơn gắn với SRM
                if move.th_receipt_expenditure_book_ids and move.th_srm_lead_id:
                    sale_order_id = self.env['sale.order'].search([('invoice_ids', 'in', move.ids)], limit=1)
                    if move.th_payment_status in ('not_paid', 'partial'):
                        # Chuyển trạng thái học phí trong phiếu chăm sóc học phí sang rỗng
                        if move.th_payment_status == 'not_paid':
                            if move.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id:
                                move.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id.th_fee_status = False
                        # Chuyển trạng thái học phí trong phiếu chăm sóc học phí sang Chưa hoàn thành
                        elif move.th_payment_status == 'partial':
                            if move.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id:
                                move.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id.th_fee_status = 'undone'
                    elif move.th_payment_status in ('paid', 'over_payment'):
                        # Chuyển trạng thái học phí trong phiếu chăm sóc học phí sang Hoàn thành
                        if move.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id:
                            move.invoice_line_ids.sale_line_ids.order_id.tuition_ticket_id.th_fee_status = 'done'
                        if move.reversed_entry_id and sale_order_id.tuition_ticket_id:
                            sale_order_id.th_refunded_invoice_srm = True
                            for rec in sale_order_id.invoice_ids:
                                if not rec.reversed_entry_id:
                                    rec.is_refund_invoice = True
                                else:
                                    continue
                            sale_order_id.th_refund_invoice_srm = False
        return res

    def unlink(self):
        '''
            Nếu xóa hóa đơn để đưa về nháp 1 đơn hàng, thì phiếu học phí tương ứng sẽ mất mã QR,
            cần cập nhật đồng bộ B2C (chạy hàm write để đồng bộ, kết quả chỉ mất mã QR ở phiếu bên B2C)
        '''
        tickets = self.env['th.tuition.ticket'].search([
            ('th_is_sync_b2c', '=', True),
            ('th_invoice_id', 'in', self.ids)
        ])
        for ticket in tickets:
            ticket.write({
                'th_invoice_id': False,
            })
        return super().unlink()

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    th_student_code = fields.Char('Mã sinh viên (Trường)')

    def write(self, vals):
        if vals.get('th_account_pay') == 'srm' and len(self.reconciled_invoice_ids) == 1:
            vals.update({
                'th_student_code': self.reconciled_invoice_ids.th_student_code
            })
        res = super(AccountPayment, self).write(vals)
        return res