from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, time, timedelta
from pytz import timezone, UTC



def th_is_working_hour(user_timezone):
    now = UTC.localize(datetime.now()).astimezone(timezone(user_timezone or 'Asia/Ho_Chi_Minh')).replace(tzinfo=None)
    weekday = now.weekday()  # Thứ hai = 0, chủ nhật = 6
    current_time = now.time()

    # Giờ hành chính: Thứ 2 - Thứ 5: 08:00 - 18:00
    if weekday in range(0, 5):
        return time(8, 0) <= current_time <= time(18, 0)

    # Thứ 7: Chỉ tính giờ hành chính đến 13:00
    elif weekday == 5:
        return time(8, 0) <= current_time <= time(13, 0)

    return False

class SalesOrder(models.Model):
    _inherit = "sale.order"

    th_crm_major_id = fields.Many2one(string='Ngành đăng ký', related='opportunity_id.th_major_id')
    th_crm_school = fields.Many2one(string='Trường học', related='opportunity_id.th_origin_id')
    th_admissions_station_id = fields.Many2one(string='Trạm tuyển sinh', related='opportunity_id.th_admissions_station_id')
    th_admissions_region_id = fields.Many2one(string='Vùng tuyển sinh', related='opportunity_id.th_admissions_region_id')
    th_place_of_birth_crm_id = fields.Many2one(string='Nơi sinh', related='opportunity_id.th_place_of_birth_id')
    th_graduation_system_crm_id = fields.Many2one(string='Hệ tốt nghiệp', related='opportunity_id.th_graduation_system_id')
    th_data_getfly = fields.Text(string="Data Getfly", copy=False)
    th_is_refund_tuition = fields.Boolean(string="Là đơn hàng cần hoàn học phí", copy=False)
    th_is_refunded_tuition = fields.Boolean(string="Là đơn hàng đã hoàn học phí", copy=False,related="opportunity_id.th_is_refunded_tuition",store=True)
    th_tuition_handed = fields.Selection(related='opportunity_id.th_tuition_handed', store=True)
    th_fees = fields.Boolean(related='opportunity_id.th_fees', store=True)
    th_name_invoice = fields.Char(string="Tên hóa đơn", copy=False, readonly=True)
    th_responsibly_crm = fields.Many2one(string="Người phụ trách cơ hội", related='opportunity_id.user_id')
    th_opportunity_name = fields.Char(string="Mã cơ hội CRM", compute="_compute_th_opportunity_name", store=True)
    th_type_order = fields.Selection([('tuition', 'Học phí'), ('fee', 'Lệ phí'), ('summary', 'Tổng hợp')], string="Loại đơn hàng",tracking=True)
    th_recheck_reason = fields.Many2one('th.recheck.reason',string="Lý do xét lại", readonly=True)
    th_admission_status = fields.Selection(string='Trạng thái xét tuyển',related="opportunity_id.th_admission_status",store=True)

    @api.model_create_multi
    def create(self, values):
        # Add code here
        if self._context.get('sale_order_from_srm', False):
            res = super(SalesOrder, self).create(values)
        else:
            for val in values:
                if not val.get('order_line', False) and self._context.get('active_model', '') == 'crm.lead':
                    raise ValidationError(_("Tồn tại đơn hàng chưa có sản phẩm. Vui lòng kiểm tra lại"))
                # check_sale = self.env['sale.order'].sudo().search([('opportunity_id', '=', val.get('opportunity_id', False)), ('opportunity_id', '!=', False)])
                # if len(check_sale) > 0:
                #     raise ValidationError("Đơn hàng đã có, vui lòng không tạo nữa!")
            res = super(SalesOrder, self).create(values)
            if 'crm' in res.mapped('th_sale_order'):
                res.name = 'CRM-' + res.name
                res.th_recheck_reason = res.opportunity_id.th_recheck_reason
            # for record in res:
            #     if record.filtered(lambda d: not d.order_line):
            #         raise ValidationError(_("Tồn tại đơn hàng chưa có sản phẩm. Vui lòng kiểm tra lại"))
            if self._context.get('create_invoice') and res.th_sale_order == 'crm':
                for rec in res:
                    rec.action_confirm()
                    self.env['sale.advance.payment.inv'].with_context(active_ids=res.ids).create({'advance_payment_method': 'delivered'}).create_invoices()
                    rec.th_name_invoice = rec.invoice_ids[0].name if rec.invoice_ids else ''
                    for invoice in rec.invoice_ids:
                        invoice = invoice.sudo()
                        invoice.th_crm_lead_id = rec.opportunity_id.id
                        auto_next_level = invoice.th_crm_lead_id.th_auto_next_level()
                        if auto_next_level:
                            invoice.th_crm_lead_id.stage_id = auto_next_level.th_crm_level
                        invoice.th_account_move = 'crm'
        return res

    def write(self, values):
        res = super(SalesOrder, self).write(values)
        return res

    def action_handed_wait_for_confirmation(self):
        view_id = self.env.ref('th_crm.th_crm_lead_handed_wait_for_confirmation_view_form').id
        opportunity_id = self.env['crm.lead'].search([('id', '=', self.opportunity_id.id)])
        if not opportunity_id:
            raise ValidationError(_("Không tìm thấy cơ hội của đơn hàng, vui lòng kiểm tra lại"))
        return {
            'name': 'Chờ xác nhận',
            'view_mode': 'form',
            'res_model': 'crm.lead',
            'type': 'ir.actions.act_window',
            'views': [[view_id, 'form']],
            'target': 'new',
            'res_id': opportunity_id.id,
        }

    def action_th_refund_tuition(self):
        return self.env['ir.actions.actions']._for_xml_id('th_crm.th_refund_tuition_action')

    def th_action_create_refund_invoice(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_crm.action_view_popup_refund_th_invoice")
        action['context'] = {'default_order_id': self.id}
        return action

    def action_cancel(self):
        if self.th_sale_order == 'crm':
            if not self.env.user.has_group('th_crm.th_group_admin_crm'):
                raise ValidationError(_("Bạn không có quyền hủy đơn hàng. Liện hệ với admin để hủy!"))
        rec = super().action_cancel()
        return rec

    @api.depends('opportunity_id')
    def _compute_th_opportunity_name(self):
        for rec in self:
            rec.th_opportunity_name = False
            if rec.opportunity_id:
                rec.th_opportunity_name = rec.opportunity_id.name.split(']')[0].strip('[')

    # Nút Action đưa tất cả đơn hàng về trạng thái Nháp hàng loạt nếu đơn hàng không có hóa đơn
    def th_back_to_draft(self):
        if th_is_working_hour(self.env.user.tz):
            raise UserError(
                "Chức năng này chỉ được phép thực hiện ngoài giờ hành chính.\n\n"
                "Giờ hành chính:\n"
                "  • Thứ Hai đến Thứ Sáu: 08:00 - 18:00\n"
                "  • Thứ Bảy: 08:00 - 13:00\n\n"
                "Vui lòng thao tác \"ngoài\" khung thời gian trên."
            )
        for order in self:
            if order.state != 'draft' and order.th_sale_order in ('crm', 'srm'):
                order._action_cancel()
                if order.invoice_ids:
                    raise UserError('Các đơn hàng không có hóa đơn mới có thể đưa về nháp')
                order.action_draft()

    # Nút Action chuyển từ nháp sang đơn bán hàng
    def th_draft_to_order(self):
        if th_is_working_hour(self.env.user.tz):
            raise UserError(
                "Chức năng này chỉ được phép thực hiện ngoài giờ hành chính.\n\n"
                "Giờ hành chính:\n"
                "  • Thứ Hai đến Thứ Sáu: 08:00 - 18:00\n"
                "  • Thứ Bảy: 08:00 - 13:00\n\n"
                "Vui lòng thao tác \"ngoài\" khung thời gian trên."
            )
        for order in self:
            if order.th_sale_order == 'crm' and order.state == 'draft':
                order.action_confirm()

    # tạo mới từng đơn khi chạy trong jobs
    def th_create_new_invoice(self, datas):
        try:
            for rec in datas:
                if rec.th_sale_order == 'crm' and rec.state == 'sale':
                    rec._create_invoices(rec)
                else:
                    continue
        except Exception as e:
            print(e)  # Ghi log lỗi
            return {"error": e}

    # Tạo mới hóa đơn, đưa vào job queue
    def th_action_create_invoices(self):
        # active_ids = self.env['sale.order'].browse(self._context.get('active_ids'))
        orders_crm = []
        for i in range(0, len(self.ids), 100):
            orders_crm.append(self[i:i + 100])
        for rec in orders_crm:
            rec.with_delay(channel='root.transaction').th_create_new_invoice(rec)

