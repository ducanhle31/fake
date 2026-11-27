# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from datetime import timedelta, datetime, date
from dateutil.relativedelta import relativedelta
from odoo.addons.resource.models.resource import float_to_time
from decimal import Decimal, ROUND_HALF_UP


class ThReportPartnerAPM(models.TransientModel):
    _name = 'report.th.apm.export.partner'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Báo cáo doanh thu đơn vị sở hữu'

    def _get_th_ownership_ids(self):
        if self.env.user.has_group('th_apm.apm_group_partner_manager'):
            return [('th_user_apm_b2b_ids', 'in', self.env.user.ids)]
        else:
            return []

    name = fields.Char(string="Tên hiển thị",
                       default="Báo cáo doanh thu đơn vị sở hữu")
    th_apm_id = fields.Many2one("th.apm", "APM")
    # user_id = fields.Many2one('res.users',
    #                           required=True,
    #                           default=lambda self: self.env.user.id,
    #                           string='Người dùng')
    th_user_apm_ids = fields.Many2many("res.users", "th_apm_export_partner_ref",
                                       string="Nhân viên",
                                       required=True)
    th_ownership_ids = fields.Many2many("th.ownership.unit",
                                        "th_apm_export_ownership_ref",
                                        string="Đơn vị sở hữu",
                                        domain=_get_th_ownership_ids,
                                        required=True)
    th_product_ids = fields.Many2many("product.product", "th_apm_product_partner_ref", string="Sản phẩm")
    th_product_domain_ids = fields.Many2many(comodel_name='product.product',string='Domain Product Categories',compute='_compute_th_product_domain_ome')
    th_date_from = fields.Date("Từ ngày")
    th_date_to = fields.Date("Đến ngày")
    preview = fields.Html()

    @api.depends('th_product_ids')
    def _compute_th_product_domain_ome(self):
        for rec in self:
            if self._context.get('origin') == 'vstep':
                vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
                rec.th_product_domain_ids = self.env['product.product'].search([('categ_id.th_origin_ids', 'in', vstep_origin.id)]).ids
            elif self._context.get('origin') == 'ome':
                vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')
                rec.th_product_domain_ids = self.env['product.product'].search(
                    [('categ_id.th_origin_ids', 'in', vmc_origin.id)]).ids
            elif self._context.get('origin') == 'ielts':
                ielts_origin = self.env.ref('th_setup_parameters.th_origin_ielts')
                rec.th_product_domain_ids = self.env['product.product'].search(
                    [('categ_id.th_origin_ids', 'in', ielts_origin.id)]).ids
            elif self._context.get('origin') == 'hsk':
                hsk_origin = self.env.ref('th_setup_parameters.th_origin_hsk')
                rec.th_product_domain_ids = self.env['product.product'].search(
                    [('categ_id.th_origin_ids', 'in', hsk_origin.id)]).ids
            elif self._context.get('origin') == 'jlpt':
                jlpt_origin = self.env.ref('th_apm_jlpt.th_origin_jlpt')
                rec.th_product_domain_ids = self.env['product.product'].search(
                    [('categ_id.th_origin_ids', 'in', jlpt_origin.id)]).ids
            else:
                rec.th_product_domain_ids = self.env['product.product'].search([]).ids
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        if self.env.user.has_group('th_apm.group_apm_administrator'):
            defaults['th_user_apm_ids'] = self.env['res.users'].search(
                [('groups_id', '=', self.env.ref('th_apm.group_apm_user').id)]).ids
        elif self.env.user.has_group('th_apm.group_apm_leader'):
            defaults['th_user_apm_ids'] = self.env['th.apm.team'].search(
                [('manager_id', '=', self.env.user.id)]).mapped('th_member_ids').ids + [self.env.user.id]
        elif self.env.user.has_group('th_apm.group_apm_user'):
            defaults['th_user_apm_ids'] = self.env.user.ids
        return defaults

    @api.constrains('th_date_from', 'th_date_to')
    def _check_date_range(self):
        for rec in self:
            if rec.th_date_to and rec.th_date_from and rec.th_date_to < rec.th_date_from:
                raise ValidationError("Ngày kết thúc không thể nhỏ hơn ngày bắt đầu.")
            if not rec.th_date_from or not rec.th_date_to:
                raise ValidationError("Vui lòng điền vào cả hai trường 'Từ ngày' và 'Đến ngày'.")

    def th_preview_report_apm_partner(self):
        for wizard in self:
            ir_ui_view = wizard.env['ir.ui.view']
            data = {
                "th_user_apm_ids": self.th_user_apm_ids.ids,
                "th_ownership_ids": self.th_ownership_ids.ids,
                "th_product_ids": self.th_product_ids.ids,
                "date_from": self.th_date_from,
                "date_to": self.th_date_to
            }
            datas = self.get_data(data)
            wizard.preview = ir_ui_view._render_template(
                    'th_module_report.th_preview_apm_report_partner',
                    {'datas': datas}
             )

    def action_export_report_apm(self):
        data = {
            "th_user_apm_ids": self.th_user_apm_ids.ids,
            "th_ownership_ids": self.th_ownership_ids.ids,
            "th_product_ids": self.th_product_ids.ids,
            "date_from": self.th_date_from,
            "date_to": self.th_date_to
        }
        return self.env.ref('th_module_report.th_apm_report_partner').report_action(self, data=data)

    def generate_xlsx_report(self, workbook, data, export):
        apm_report = workbook.add_worksheet('Báo cáo sản phẩm và doanh thu APM')
        data_sql = self.get_data(data)
        header_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1})
        title_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 12, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True})
        normal_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '@', 'align': 'center','right': 1, 'bottom': 3})
        num_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '#,##0', 'right': 1, 'text_wrap': True, 'bottom': 3})
        num_format_tt = workbook.add_format(
            {'bold': True,'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '#,##0', 'right': 1, 'text_wrap': True, 'bottom': 3})
        date_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'dd/mm/yyyy hh:mm:ss', 'right': 1,
             'bottom': 3})
        format2 = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter', 'right': 1, 'bottom': 3})
        #
        # Generate header
        apm_report.merge_range("A1:F1", "Báo cáo sản phẩm và doanh thu " + ",".join(export.th_ownership_ids.mapped('name')), title_format)
        apm_report.merge_range("A2:F2", f"{export.th_date_from.strftime('%d/%m/%Y')} đến {export.th_date_to.strftime('%d/%m/%Y')}", title_format)
        apm_report.write(3, 0, 'STT:', header_format)
        apm_report.write(3, 1, 'Đơn vị sở hữu', header_format)
        apm_report.write(3, 2, 'Sản phẩm', header_format)
        apm_report.write(3, 3, 'Số lượng', header_format)
        apm_report.write(3, 4, 'Doanh thu gốc', header_format)
        apm_report.write(3, 5, 'Doanh thu sau áp mã', header_format)
        def _get_values_row(stt,start_row_rq,data_report):
            apm_report.write(start_row_rq, 0, stt, normal_format)
            apm_report.write(start_row_rq, 1, data_report.get('ownership_unit'), normal_format)
            apm_report.write(start_row_rq, 2, data_report.get('partner_ref') if data_report.get('partner_ref') else '', normal_format)
            apm_report.write(start_row_rq, 3, data_report.get('quantity_sold') if data_report.get('quantity_sold') else 0, normal_format)
            apm_report.write(start_row_rq, 4, data_report.get('original_revenue') if data_report.get('original_revenue') else 0, num_format)
            apm_report.write(start_row_rq, 5, data_report.get('after_discount_revenue') if data_report.get('after_discount_revenue') else 0, num_format)
        start_row_rq = 4
        stt = 1
        task_number = 0
        product_qty = 0
        original_revenue_number = 0
        after_discount_revenue_number = 0
        for dt in data_sql:
            #dt demo {'after_discount_revenue': 444.0-Doanh thu sau áp mã,
            #  'ownership_unit': 'PTML- ten doi tac',
            #  'original_revenue': 444.0,
            #  'partner_ref': 'Ten san pham',
            #  'quantity_sold': 2.0- số lượng}
            row_user = start_row_rq

            _get_values_row(stt,start_row_rq,dt)
            start_row_rq += 1
            stt += 1
            product_qty += dt.get('quantity_sold') if dt.get('quantity_sold') else 0
            original_revenue_number += dt.get('original_revenue') if dt.get('original_revenue') else 0
            after_discount_revenue_number += dt.get('after_discount_revenue') if dt.get('after_discount_revenue') else 0
        apm_report.write(start_row_rq, 0, 'Tổng', header_format)
        apm_report.write(start_row_rq, 1, '', header_format)
        apm_report.write(start_row_rq, 2, task_number if task_number else '', header_format)
        apm_report.write(start_row_rq, 3, product_qty if product_qty else 0, header_format)
        apm_report.write(start_row_rq, 4, original_revenue_number if original_revenue_number else 0, num_format_tt)
        apm_report.write(start_row_rq, 5, after_discount_revenue_number if after_discount_revenue_number else 0, num_format_tt)
        start_row_rq += 1
        #
        # # Generate data online
        # time_format = workbook.add_format(
        #     {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'hh:mm', 'right': 1, 'bottom': 3})
        # project_ids = self.env['th.project.project'].search([('id', '=', int(data['th_project_id']))])
        # for rec in project_ids:
        #     start_row_rq = 4
        #     stt = 1
        #     task_about_time = self.env['th.project.task'].search([('project_id', '=', rec.id),('th_finish_date', '<=', data['date_to']), ('th_finish_date', '>=', data['date_from']), ('user_ids', 'in', [data['user_id']])])
        #     for res in task_about_time:
        #         apm_report.write(start_row_rq, 0, stt, normal_format)
        #         apm_report.write(start_row_rq, 1, res.name, normal_format)
        #         apm_report.write(start_row_rq, 2, res.description if res.description else '', normal_format)
        #         apm_report.write(start_row_rq, 3, str(res.th_finish_date), date_format)
        #         apm_report.write(start_row_rq, 4, str(res.date_deadline) if res.date_deadline else '', date_format)
        #         apm_report.write(start_row_rq, 5, res.th_difficulty if res.th_difficulty else '', normal_format)
        #         start_row_rq += 1
        #         stt += 1
        #     # Format Excel
        apm_report.set_column("A:A", 5)
        apm_report.set_column("B:B", 25)
        apm_report.set_column("C:C", 50)
        apm_report.set_column("D:D", 20)
        apm_report.set_column("E:E", 15)
        apm_report.set_column("F:F", 15)

    def get_data(self, data=None):
        from_date = data.get('date_from')
        to_date = data.get('date_to')
        # user_id = data.get('user_id')
        empty_partner_apm = self.env['th.ownership.unit'].search([]).ids
        convert_partner_apm = ','.join([str(i) for i in empty_partner_apm]) if empty_partner_apm else ''
        ownership_unit_ids = ','.join([str(i) for i in data.get('th_ownership_ids')]) if data.get('th_ownership_ids') else convert_partner_apm
        empty_user_apm = self.env['res.users'].search([]).ids
        convert_user_apm = ','.join([str(i) for i in empty_user_apm]) if empty_user_apm else ''
        user_apm_ids = ','.join([str(i) for i in data.get('th_user_apm_ids')]) if data.get('th_user_apm_ids') else convert_user_apm
        empty_product = self.env['product.product'].search([]).ids
        convert_value = ','.join([str(i) for i in empty_product]) if empty_product else ''
        product_ids = ','.join([str(i) for i in data.get('th_product_ids')]) if data.get('th_product_ids') else convert_value
        total_quantity_sold = 0
        total_original_revenue = 0
        total_after_discount_revenue = 0
        sql = """
            WITH sale_data AS (SELECT sol.product_id,
                                      tou.name                           AS ownership_unit,
                                      sol.th_partner_ref                 AS partner_ref,
                                      sol.product_uom_qty,
                                      sol.price_unit,
                                      so.amount_total,
                                      sol.th_allocation_value            AS th_allocation_value,
                                      COUNT(*) OVER (PARTITION BY so.id) AS line_count
                               FROM sale_order_line sol
                                        JOIN sale_order so ON sol.order_id = so.id
                                        JOIN product_product pp ON sol.product_id = pp.id
                                        JOIN th_apm apm ON so.th_apm_id = apm.id
                                        JOIN th_ownership_unit tou ON apm.th_ownership_unit_id = tou.id
                               WHERE sol.is_service IS NOT TRUE
                                 AND so.state = 'sale'
                                 AND so.th_complete_payment = TRUE
                                 AND pp.default_code IS NOT NULL
                                 AND so.th_apm_id IS NOT NULL
                                 AND so.th_final_payment_date BETWEEN %s AND %s
                                 AND (apm.th_ownership_unit_id = ANY (STRING_TO_ARRAY(%s, ',')::INTEGER[]) OR %s = '0')
                                 AND ((apm.th_user_id = ANY (STRING_TO_ARRAY(%s, ',')::INTEGER[]) OR %s = '0') OR
                                      (apm.create_uid = ANY (STRING_TO_ARRAY(%s, ',')::INTEGER[]) OR %s = '0') OR
                                      (so.user_id = ANY (STRING_TO_ARRAY(%s, ',')::INTEGER[]) OR %s = '0') OR
                                      (so.create_uid = ANY (STRING_TO_ARRAY(%s, ',')::INTEGER[]) OR %s = '0'))
                                 AND (sol.product_id = ANY (STRING_TO_ARRAY(%s, ',')::INTEGER[]) OR %s = '0')),
                 revenue_data AS (SELECT ownership_unit,
                                         product_id,
                                         partner_ref,
                                         SUM(product_uom_qty)                    AS quantity_sold,
                                         SUM(price_unit)                         AS original_revenue,
                                         SUM(amount_total * th_allocation_value) AS after_discount_revenue
                                  FROM sale_data
                                  GROUP BY ownership_unit, product_id, partner_ref)
            SELECT ownership_unit,
                   partner_ref,
                   quantity_sold,
                   SUM(original_revenue)       AS original_revenue,
                   SUM(after_discount_revenue) AS after_discount_revenue
            FROM revenue_data
            GROUP BY ownership_unit, partner_ref, quantity_sold
        """
        if self._context.get('origin') == 'ome':
            # Lọc sản phẩm VMC dựa trên th_origin_ids
            vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')
            empty_product = self.env['product.product'].search([('categ_id.th_origin_ids', 'in', vmc_origin.id)]).ids
            convert_value = ','.join([str(i) for i in empty_product]) if empty_product else ''
            product_ids = ','.join([str(i) for i in data.get('th_product_ids')]) if data.get('th_product_ids') else convert_value
        elif self._context.get('origin') == 'vstep':
            # Lọc sản phẩm VSTEP dựa trên th_origin_ids
            vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
            empty_product = self.env['product.product'].search([('categ_id.th_origin_ids', 'in', vstep_origin.id)]).ids
            convert_value = ','.join([str(i) for i in empty_product]) if empty_product else ''
            product_ids = ','.join([str(i) for i in data.get('th_product_ids')]) if data.get('th_product_ids') else convert_value
        elif self._context.get('origin') == 'ielts':
            # Lọc sản phẩm eIELTS dựa trên th_origin_ids
            ielts_origin = self.env.ref('th_setup_parameters.th_origin_ielts')
            empty_product = self.env['product.product'].search([('categ_id.th_origin_ids', 'in', ielts_origin.id)]).ids
            convert_value = ','.join([str(i) for i in empty_product]) if empty_product else ''
            product_ids = ','.join([str(i) for i in data.get('th_product_ids')]) if data.get('th_product_ids') else convert_value
        elif self._context.get('origin') == 'hsk':
            # Lọc sản phẩm hsk dựa trên th_origin_ids
            hsk_origin = self.env.ref('th_setup_parameters.th_origin_hsk')
            empty_product = self.env['product.product'].search([('categ_id.th_origin_ids', 'in', hsk_origin.id)]).ids
            convert_value = ','.join([str(i) for i in empty_product]) if empty_product else ''
            product_ids = ','.join([str(i) for i in data.get('th_product_ids')]) if data.get('th_product_ids') else convert_value
        elif self._context.get('origin') == 'jlpt':
            # Lọc sản phẩm jlpt dựa trên th_origin_ids
            jlpt_origin = self.env.ref('th_apm_jlpt.th_origin_jlpt')
            empty_product = self.env['product.product'].search([('categ_id.th_origin_ids', 'in', jlpt_origin.id)]).ids
            convert_value = ','.join([str(i) for i in empty_product]) if empty_product else ''
            product_ids = ','.join([str(i) for i in data.get('th_product_ids')]) if data.get('th_product_ids') else convert_value

        params = (
            from_date, to_date, ownership_unit_ids, ownership_unit_ids, user_apm_ids,
            user_apm_ids, user_apm_ids, user_apm_ids, user_apm_ids, user_apm_ids, user_apm_ids, user_apm_ids,
            product_ids, product_ids
        )
        self._cr.execute(sql, params)
        data_new = self._cr.dictfetchall()
        if data_new:
            return data_new
        else:
            return []

    # Query lấy quyền Theo dõi cơ hội đối tác
    """
        AND EXISTS (SELECT 1
                    FROM res_groups_users_rel rgur
                             JOIN res_groups rg ON rgur.gid = rg.id
                             JOIN ir_model_data imd ON imd.res_id = rgur.gid
                    WHERE rgur.uid = %s
                      AND imd.name = 'apm_group_partner_manager')
    """
