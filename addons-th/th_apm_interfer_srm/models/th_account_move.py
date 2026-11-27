from odoo import models, fields, api, _
from datetime import datetime, timedelta, date
from odoo.exceptions import ValidationError


class AccountMove(models.Model):
    _inherit = 'account.move'

    # Override hàm compute trạng thái thu chi
    def _compute_th_payment_status(self):
        res = super(AccountMove, self)._compute_th_payment_status()
        for move in self:
            if move.state == 'posted' and move.th_apm_lead_id.th_stage_id.th_last_status:
                # Tạo sinh viên từ đơn hàng VSTEP
                if move.th_receipt_expenditure_book_ids and move.th_apm_lead_id and move.th_apm_lead_id.sudo().th_origin_id.is_vstep and move.th_payment_status in (
                        'paid', 'over_payment'):
                    srm_apm = self.env['th.student'].sudo().search([('th_apm_id', '=', move.th_apm_lead_id.id)], limit=1)
                    lead_apm = move.th_apm_lead_id.sudo()
                    sale_order_id = self.env['sale.order'].search([('invoice_ids', 'in', move.ids)], limit=1)
                    vstep_origin = lead_apm.th_origin_id
                    if not srm_apm:
                        vals = {
                            'th_partner_id': lead_apm.th_partner_id.id,
                            'th_opportunity_code_crm': lead_apm.name_id_sequence,
                            'th_caregiver_in_CRM_id': lead_apm.th_user_id.id,
                            'th_owner_id': lead_apm.th_ownership_unit_id.id,
                            'th_source_group_id': lead_apm.th_source_group_id.id,
                            'is_vstep': True,
                            'th_origin_id': vstep_origin.id,
                            'th_apm_id': move.th_apm_lead_id.id,
                            'th_product_ids': [(6, 0, sale_order_id.order_line.mapped('product_id').ids)],
                            'th_student_code': sale_order_id.name,
                            'th_fee_status': 'done'
                        }
                        self.env['th.student'].sudo().create(vals)
                    else:
                        new_list = sale_order_id.order_line.mapped('product_id').ids
                        new_list.extend(srm_apm.sudo().th_product_ids.ids)
                        srm_apm.sudo().write({'th_product_ids': [(6, 0, new_list)]})
        return res
