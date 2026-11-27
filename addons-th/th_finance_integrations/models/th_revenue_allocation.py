from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
import xlrd
import base64


class ThRevenueProductLine(models.Model):
    _name = 'th.revenue.allocation'
    _description = 'Đợt phân bổ doanh thu'

    name = fields.Char('Tên đợt phân bổ')
    th_origin_id = fields.Many2one('th.origin', string="Trường")
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('proceed', 'Tiến hành'),
        ('completed', 'Hoàn thành')
    ], string='Trạng thái', tracking=True)
    th_revenue_product_ids = fields.One2many('th.account.move.line', 'th_revenue_allocation_id', string="Chi tiết doanh thu theo sản phẩm")
    th_revenue_product_ids_count = fields.Integer(compute='_compute_th_revenue_product_ids_count', string='Doanh thu phân bổ theo sản phẩm')
    th_revenue_list = fields.Binary(string="Danh sách được phân bổ")
    th_handover_ids = fields.Many2one('th.hand.over.money', string="Đợt bàn giao doanh thu")
    th_handover_ids_count = fields.Integer(compute='_compute_th_handover_ids_count', string='Đợt bàn giao')

    # tính số lượng chi tiết doanh thu theo sản phẩm phân bổ
    def _compute_th_revenue_product_ids_count(self):
        for rec in self:
            revenue_count = self.env['th.account.move.line'].search_count(
                [('th_revenue_allocation_id', '=', rec.id)])
            rec.th_revenue_product_ids_count = revenue_count

    # tính số lượng đợt bàn giao doanh thu
    def _compute_th_handover_ids_count(self):
        for rec in self:
            handover_count = self.env['th.hand.over.money'].search_count(
                [('th_handover_account_move_line_ids.th_revenue_allocation_id', '=', rec.id)])
            rec.th_handover_ids_count = handover_count

    def action_open_revenue_product(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_select_module.action_th_account_move_line')
        lead_lists = self.env['th.account.move.line'].search(
            [('th_revenue_allocation_id', '=', self.id)])
        action['domain'] = [('id', 'in', lead_lists.ids)]
        action['context'] = {'create': 0}
        return action

    def action_open_revenue_handover(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('th_finance_integrations.action_th_hand_over_money')
        action.update({
            'domain': [('th_revenue_allocation_id', '=', self.id)],
            'context': {
                'create': 0,
                'default_th_revenue_allocation_id': self.id,
            }
        })
        return action

    def action_check_list(self):
        for rec in self:
            if not rec.th_revenue_list:
                raise ValidationError(_('Cần thiết lập danh sách!'))
            else:
                wb = xlrd.open_workbook(file_contents=base64.decodebytes(rec.th_revenue_list))
                sheet = wb.sheet_by_index(0)
                for i in range(1, sheet.nrows):
                    row = sheet.row_values(i)
                    if row[0]:
                        id_line = int(row[0])
                    else:
                        continue
                    th_revenue_product_ids = self.env['th.account.move.line'].sudo().search(
                        [('th_crm_lead_id', '=', id_line), ('th_revenue_allocation_id', '=', False)])
                    if th_revenue_product_ids:
                        for revenue in th_revenue_product_ids:
                            revenue = revenue.sudo()
                            revenue.th_revenue_allocation_id = rec.id
                            revenue.stage = 'l2'

    # mở wizard chọn từ danh sách dữ liệu phân bổ
    def action_select_list(self):
        for record in self:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Chọn danh sách dữ liệu phân bổ',
                'res_model': 'th.revenue.selection.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_allocation_id': record.id,
                },
                'views': [(self.env.ref('th_finance_integrations.view_revenue_selection_wizard').id, 'form')],
            }

    # mở wizard chọn từ danh sách dữ liệu bàn giao
    def action_handover_list(self):
        self.ensure_one()
        move_lines = self.th_revenue_product_ids.filtered(
            lambda l: not l.th_handover_id
        )

        return {
            'type': 'ir.actions.act_window',
            'name': 'Chọn danh sách dữ liệu bàn giao',
            'res_model': 'th.revenue.handover.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_th_move_line_ids': [(6, 0, move_lines.ids)],
                'default_th_revenue_allocation_id': self.id,
            },
            'views': [(self.env.ref('th_finance_integrations.view_revenue_handover_wizard').id, 'form')],
        }