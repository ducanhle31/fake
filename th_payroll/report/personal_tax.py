from odoo import api, fields, models, Command, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_round
from odoo.tools.misc import format_date
from datetime import timedelta, datetime, date, time
from dateutil.rrule import *


class THPersonalTax(models.AbstractModel):
    _name = 'th.personal.tax'
    _inherit = "th.report"
    _description = 'Th Personal Tax'

    filter_date = {
        'mode': 'range',
        'filter': 'this_month',
    }
    filter_product = False

    def index_child_header(self, options):
        index = [[7, 0, 9], [17, 9, 14]]
        return index

    @api.model
    def _get_columns_name(self, options):
        columns_names = [
            {'name': f'STT', 'rowspan': 2, 'style': 'width:100px !important; border: 1px solid #e6e6e6; background-color: #C0C0C0;'},
            {'name': 'Họ và tên', 'rowspan': 2, 'style': 'width:100px; background-color: #C0C0C0;'},
            {'name': 'Mã số thuế', 'rowspan': 2, 'style': 'width:100px; background-color: #C0C0C0;'},
            {'name': 'Loại giấy tờ', 'rowspan': 2, 'style': 'width:100px; background-color: #C0C0C0;'},
            {'name': 'Số CMND/CCCD SoDCN Hộ chiếu [trường hợp chưa có MST]', 'rowspan': 2, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
            {'name': 'Cá nhân ủy quyền quyết toán thay', 'rowspan': 2, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
            {'name': 'CN nước ngoài ủy quyền quyết toán trước 12 tháng', 'rowspan': 2, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
            {'name': 'Thu nhập chịu thuế (TNCT)', 'colspan': 4, 'style': ' text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
            {'name': 'Các khoản giảm trừ', 'colspan': 5, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
            {'name': 'Thu nhập tính thuế [[21]-[12]-[14]-[15]-[17]-[18]-[19]-[20]]', 'rowspan': 2,'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
            {'name': 'Số thuế TNCN đã khấu trừ', 'rowspan': 1, 'colspan': 2, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
            {'name': 'Chi tiết kết quả quyết toán thay cho cá nhân nộp thuế', 'rowspan': 1, 'colspan': 3, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
            {'name': 'Cá nhân có số thuế được miến do có số thuế còn phải nộp từ 50.000đ trở xuống', 'rowspan': 2, 'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
        ]
        return columns_names

    @api.model
    def _get_child_columns_name(self, options):
        columns_names = [
                        {'name': 'Tổng thu nhập chịu thuế', 'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Trong đó: TNCT tại tổ chức trước khi điều chuyển (trường hợp có đánh dấu vào chi tiêu [04] Tại tờ khai 05/QTT', 'colspan': 1,'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Trong đó: thu nhập chịu thuế được miễn theo Hiệp định', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Trong đó: thu nhập chịu thuế được miễn theo quy định của Hợp đồng dầu khí', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Số lượng NTP tính giảm trừ', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Tổng số tiền giảm trừ gia cảnh', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Từ thiện, nhân đạo, khuyến học', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Bảo hiểm được trừ', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Quĩ hưu trí tự nguyện được trừ', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Tổng số thuế TNCN đã khấu trừ', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Trong đó: số thuế đã khấu trừ tại tổ chức trước khi điều chuyển [trường hợp có đánh dấu vào chỉ tiêu [04] tại tờ khai 05/QTT', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Tổng số thuế phải nộp', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Số thuế đã nộp thừa', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                        {'name': 'Số thuế còn phải nộp', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
                  ]
        return columns_names

    def _get_lines(self, options, line_id=None):
        date_from = format_date(self.env, options['date']['date_from'])
        date_to = format_date(self.env, options['date']['date_to'])
        data = self._do_query(options)
        result_lines = [{
                'id': 1,
                'level': 0,
                'name': 1,
                'columns': [
                    {'name': 1, 'style': 'background-color: none;'},
                    {'name': date_from, 'style': 'background-color: none;'},
                    {'name': date_to, 'style': 'background-color: none;'},
                    {
                        'name': 1,
                        'class': 'number', 'style': 'background-color: none;'
                    },{
                        'name': 1,
                        'class': 'number', 'style': 'background-color: none;'
                    },{
                        'name': 1,
                        'class': 'number', 'style': 'background-color: none;'
                    },{
                        'name': 1,
                        'class': 'number', 'style': 'background-color: none;'
                    },{
                        'name': 1,
                        'class': 'number', 'style': 'background-color: none;'
                    },{
                        'name': 1,
                        'class': 'number', 'style': 'background-color: none;'
                    },

                ],
            }]
        # for line in data:
        #
        #     result_line = {
        #         'id': line['default_code'],
        #         'level': 0,
        #         'name': line['name'],
        #         'columns': [
        #             {'name': line['default_code']},
        #             {'name': line['name']},
        #             {'name': date_to},
        #             {
        #                 'name': float_round(line['difot_qty'], 2),
        #                 'class': 'number',
        #             },
        #             {
        #                 'name': float_round(line['difot_qc_qty'], 2),
        #                 'class': 'number',
        #             },
        #         ],
        #     }
        #     result_lines.append(result_line)

        return result_lines

    def _do_query(self, options):
        # query = self._get_query(options)
        # self._cr.execute(query)
        # result = self._cr.dictfetchall()
        # return result
        return []
    def _get_query(self, options):
        date_from = options['date']['date_from']
        date_to = options['date']['date_to']
        product_ids = options.get('product_ids')
        tz = self.env.context.get('tz', 'utc')
        # return f'''
        #     select pt.name,
        #            pp.default_code
        #     from purchase_order_line pol
        #              join purchase_order po on pol.order_id = po.id
        #              join product_product pp on pol.product_id = pp.id
        #              join product_template pt on pp.product_tmpl_id = pt.id
        #     where po.state in ('purchase', 'done')
        #       and (po.date_planned at time zone 'utc' at time zone '{tz}')::date
        #         between '{date_from}' and '{date_to}'
        #     group by pt.name, pp.default_code;
        # '''
        return f''''''
