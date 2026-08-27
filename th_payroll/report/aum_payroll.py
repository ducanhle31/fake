from odoo import api, fields, models, Command, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_round
from odoo.tools.misc import format_date
from datetime import timedelta, datetime, date, time
from dateutil.rrule import *


class AumPayroll(models.AbstractModel):
    _name = 'aum.payroll'
    _inherit = "th.report"
    _description = 'AUM Payroll'

    filter_date = {
        'mode': 'range',
        'filter': 'this_month',
    }
    filter_product = False

    def place_value(self, number):
        return ("{:,}".format(int(number))) + self.env.company.currency_id.symbol

    def index_child_header(self, options):
        index = [[4, 0, 4], [20, 4, 36], [48, 31, 35], [54, 35, 39], [61, 39, 41]]
        return index

    def get_header(self, options):
        return [
            [
                {'name': f'Thông tin member', 'rowspan': 1, 'colspan': 18,'style': 'background-color: #F0BCE5; color: #2502BA;  border: 1'},

                {'name': 'Bảo hiểm và công đoàn phí (Theo luật) Insurance', 'rowspan': 1, 'colspan': 6,'style': 'background-color: #C6E0B4; color: #2502BA;'},

                {'name': '', 'rowspan': 1, 'colspan': 1,'style': 'background-color: #FFEFFF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 17,'style': 'background-color: #CCFFFF; color: #2502BA;'},
                # {'name': 'Lương làm việc chính thức', 'rowspan': 1, 'colspan': 10,'style': 'background-color: #00FFFF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 8,'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': 'TTTS', 'rowspan': 1, 'colspan': 7,'style': 'background-color: #EBFFE5; color: #2502BA;'},
                {'name': 'TTML', 'rowspan': 1, 'colspan': 5,'style': 'background-color: #66FF33; color: #2502BA;'},
                {'name': 'TTDL', 'rowspan': 1, 'colspan': 6,'style': 'background-color: #FBE4D5; color: #2502BA;'},
                {'name': 'HL01', 'rowspan': 1, 'colspan': 8,'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': 'HL02', 'rowspan': 1, 'colspan': 12,'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': 'TTVH', 'rowspan': 1, 'colspan': 13,'style': 'background-color: #CCFF33; color: #2502BA;'},

                {'name': '', 'rowspan': 1, 'colspan': 1,'style': 'background-color: #CCFFFF; color: #2502BA;'},

                {'name': 'Hoàn ứng, trả bù/ thu hồi', 'rowspan': 1, 'colspan': 7,'style': 'background-color: #F8CBAD; color: #2502BA;'},

                {'name': '', 'rowspan': 1, 'colspan': 1,'style': 'background-color: #ECFFB7; color: #2502BA;'},

                {'name': '', 'rowspan': 1, 'colspan': 1,'style': 'color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1,'style': 'background-color: #FFF2CC; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1,'style': 'background-color: #FFEFFF; color: #2502BA;'},
                {'name': 'Tiền lương chi trả\n (Đã khấu trừ thuế TNCN)', 'rowspan': 1, 'colspan': 5,'style': 'background-color: #CCFFCC; color: #2502BA;'},
                {'name': 'Chú thích', 'rowspan': 3, 'colspan': 2, 'style': 'text-align:center; white-space:pre-line; background-color: #FFFF00; color: #2502BA;'},
            ],
            [
                # Thông tin member
                {'name': 'TT', 'rowspan': 2, 'style': 'width:100px; background-color: #FFFF00; color: #2502BA;'},
                {'name': 'Mã thành viên ', 'rowspan': 2, 'style': 'width:1000px; background-color: #FFFF00; color: #2502BA;'},
                {'name': 'Tên thành viên', 'rowspan': 2, 'style': 'width:100px; background-color: #FFFF00; color: #2502BA;'},
                {'name': 'Tên', 'rowspan': 2, 'style': 'width:100px; background-color: #FFFF00; color: #2502BA;'},
                {'name': 'Chức danh', 'rowspan': 1, 'colspan': 2, 'style': 'width:100px; background-color: #FFE699; color: #2502BA;'},
                {'name': 'Đơn vị', 'rowspan': 1, 'colspan': 2, 'style': 'width:100px; background-color: #DDEBF7; color: #2502BA;'},
                {'name': 'Email', 'rowspan': 2, 'style': 'width:100px; background-color: #FFFF00; color: #2502BA;'},
                {'name': 'Ngày vào AUM', 'rowspan': 2, 'style': 'width:100px; background-color: #FFD966; color: #2502BA;'},
                {'name': 'Ngày bắt đầu thử việc', 'rowspan': 2, 'style': 'width:100px; background-color: #FFD966; color: #2502BA;'},
                {'name': 'Ngày kết thúc thử việc', 'rowspan': 2, 'style': 'width:100px; background-color: #FFD966; color: #2502BA;'},
                {'name': 'Ngày trở thành thành viên chính thức', 'rowspan': 2, 'style': 'width:1000px; background-color: #FFD966; color: #2502BA;'},
                {'name': 'Ngày làm việc cuối cùng', 'rowspan': 2, 'style': 'width:100px; background-color: #BDD7EE; color: #2502BA;'},
                {'name': 'Ngày bắt đầu nghỉ thai sản', 'rowspan': 1, 'colspan': 2, 'style': 'width:100px; background-color: #FFCCFF; color: #2502BA;'},
                {'name': 'Trạng thái hiện tại', 'rowspan': 2, 'style': 'width:100px; background-color: #BDD7EE; color: #2502BA;'},
                {'name': 'Số phiếu trả lương', 'rowspan': 2, 'style': 'width:100px; background-color: #BDD7EE; color: #2502BA;'},

                # Bảo hiểm và công đoàn phí (Theo luật)
                {'name': 'Bắt đầu tham gia BH từ', 'rowspan': 2, 'style': 'width:100px; background-color: #C6E0B4; color: #2502BA;'},
                {'name': 'Mã bậc lương', 'rowspan': 2, 'style': 'width:100px; background-color: #FFF2CC; color: #2502BA;'},
                {'name': 'Lương đóng BH', 'rowspan': 2, 'style': 'width:100px; background-color: #C6E0B4; color: #2502BA;'},
                {'name': 'Tổng cộng bảo hiểm và công đoàn', 'rowspan': 1, 'colspan': 3, 'style': 'width:100px; background-color: #FFE699; color: red; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'width:100px; background-color: #FFF2CC; color: red; color: #2502BA;'},

                {'name': 'Lương thử việc', 'rowspan': 1, 'colspan': 8,'style': 'background-color: #FFFF00; color: #2502BA;'},
                {'name': 'Lương chính thức', 'rowspan': 1, 'colspan': 9, 'style': 'color: #2502BA;'},
                {'name': 'Phụ cấp ngoài giờ', 'rowspan': 1, 'colspan': 2, 'style': 'background-color: #DDEBF7; color: #2502BA;'},
                {'name': 'Phụ cấp khác', 'rowspan': 1, 'colspan': 5, 'style': 'background-color: #DDEBF7; color: #2502BA;'},
                {'name': 'Tổng thu nhập cơ bản', 'rowspan': 2, 'colspan': 1, 'style': 'background-color: none; color: red;'},
                # TTTS
                {'name': 'Phụ cấp trong tháng', 'rowspan': 1, 'colspan': 2, 'style': 'background-color: #CCFFFF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FCE4D6; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FCE4D6; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FCE4D6; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FCE4D6; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FCE4D6; color: #2502BA;'},
                # TTML
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFF2CC; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFF2CC; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFF2CC; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFF2CC; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFF2CC; color: #2502BA;'},
                # TTDL
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FBE4D5; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FBE4D5; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FBE4D5; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FBE4D5; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FBE4D5; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FBE4D5; color: #2502BA;'},
                # HL01
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                # HL02
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFD5FF; color: #2502BA;'},
                # TTVH
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},

                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFFFF; color: #2502BA;'},
                # Hoàn ứng, trả bù/ thu hồi
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': ' color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': ' color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': ' color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': ' color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': ' color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': ' color: #2502BA;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFF33; color: #2502BA;'},

                {'name': 'Tổng thu nhập trong tháng \n (bao gồm cả Bảo hiểm và công đoàn phí cty đóng)', 'rowspan': 2, 'colspan': 1, 'style': 'background-color: #FFFF00; color: red;'},
                {'name': 'Tổng chi trả lương tháng Trước thuế TNCN \n (Đã giữ lại tiền bảo hiểm để nộp lên cơ quan BH)', 'rowspan': 2, 'colspan': 1, 'style': 'color: red;'},
                {'name': 'Thuế TNCN \n(Kế toán nhập tiền thuế vào đây)', 'rowspan': 2, 'colspan': 1, 'style': 'background-color: #FFF2CC; color: #0000CC;'},
                {'name': 'Lương chi trả sau thuế TNCN)', 'rowspan': 2, 'colspan': 1, 'style': 'background-color: #FFEFFF; color: #0000CC;'},
                # Tiền lương chi trả
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #FFCCFF; color: #0000CC;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFFFF; color: #0000CC;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFFFF; color: #0000CC;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFFFF; color: #0000CC;'},
                {'name': '', 'rowspan': 1, 'colspan': 1, 'style': 'background-color: #CCFFFF; color: #0000CC;'},
            ],
        ]

    def _get_child_columns_name(self, options):
        this_year = datetime.now().year
        # today = datetime.strptime(data['today'], '%Y-%m-%d').date()
        today = date.today()
        return [
            # Chức danh
            {'name': 'Chức danh', 'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFE699; color: #2502BA;'},
            {'name': 'Mã', 'colspan': 1,'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFE699; color: #2502BA;'},
            # Đơn vị
            {'name': 'Đơn vị', 'colspan': 1,'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #DDEBF7; color: #2502BA;'},
            {'name': 'Mã', 'colspan': 1,'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #DDEBF7; color: #2502BA;'},
            # Ngày bắt đầu nghỉ thai sản
            {'name': 'Từ', 'colspan': 1,'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFCCFF; color: #2502BA;'},
            {'name': 'Đến', 'colspan': 1,'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFCCFF; color: #2502BA;'},
            # Bảo hiểm và công đoàn phí (Theo luật)/ Tổng cộng bảo hiểm và công đoàn
            {'name': 'AUM', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFE699; color: red;'},
            {'name': 'Member(BH)', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFE699; color: red;'},
            {'name': 'Tổng', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFE699; color: red;'},

            {'name': 'Lương cơ bản (Hưởng theo ngày công)', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: red;'},
            # Lương thử việc
            {'name': 'Từ', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Đến', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': '#ngày', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line;  color: #2502BA;'},
            {'name': 'Hệ số thử việc', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFFF00; color: red;'},
            {'name': '#ngày công thực tế', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: #2502BA;'},
            {'name': '#ngày nghỉ lễ tết có hưởng lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: #2502BA;'},
            {'name': '#ngày được trả lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: red;'},
            {'name': 'I \n Lương thử việc theo ngày công', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: red;'},
            # Lương chính thức
            {'name': 'Từ', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Đến', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': '#ngày', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': '#ngày công thực tế', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: #2502BA;'},
            {'name': '#ngày nghỉ phép', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: #2502BA;'},
            {'name': '#ngày nghỉ chế độ', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: #2502BA;'},
            {'name': '#ngày nghỉ lễ tết có hưởng lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: #2502BA;'},
            {'name': '#ngày được trả lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: red;'},
            {'name': 'II \n Lương theo ngày công', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FCE4D6; color: red;'},
            # Phụ cấp ngoài giờ
            {'name': '#ngày', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #E2EFDA; color: #2502BA;'},
            {'name': 'Tiền làm ngoài giờ', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #E2EFDA; color: #2502BA;'},
            # Phụ cấp khác
            {'name': 'Phụ cấp ăn trưa', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #CCFF33; color: #2502BA;'},
            {'name': 'Phụ cấp xăng xe đi lại', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFE699; color: #2502BA;'},
            {'name': 'KPI 2 \n(Phụ cấp trách nhiệm - cố định với Khối Kinh doanh)', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C6E0B4; color: #2502BA;'},
            {'name': 'Phụ cấp biệt phái', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #FFDDFF; color: #2502BA;'},
            {'name': 'Tổng phụ cấp và KPI cơ bản', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #66FF33; color: red;'},
            # Phụ cấp trong tháng
            {'name': 'Phụ cấp 1 (Quản lý, chương trình mới)', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Phụ cấp 2 (các công việc khác, phạt)', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            # TTTS
            {'name': 'BOF', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'CN', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Y/N', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Số L8/L5b', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương/ Tiền tạm ứng', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: red;'},
            # TTML
            {'name': 'Y/N', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'L8/ Số khóa VMC/Số người tham gia sự kiện', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền theo kênh truyền hình', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tổng lương sảnh phẩm PTML', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: red;'},
            # TTDL
            {'name': 'Y/N', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Số hồ sơ thu đủ', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Số L2', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tổng lương sản phẩm TTDL', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: red;'},
            # HL01
            {'name': 'Y/N', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Hệ số môn Cử nhân', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Hệ số môn ngắn hạn', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Quản lý giáo viên', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tổng tiền lương HL01', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: red;'},
            # HL02
            {'name': 'Y/N', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Biên tập nội dung', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Quay video', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Biên tập video', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Quay demo', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Sản xuất demo', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tổng tiền lương HL02', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: red;'},
            # TTVH
            {'name': 'Y/N', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'HPĐH', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'HPQH', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Quản lý HT', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'TS cử nhân', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'TS ngắn hạn', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tiền lương', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tổng tiền lương TTVH', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: red;'},
            {'name': 'Tổng  lương theo năng suất', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: #C00000;'},

            {'name': 'Tổng lương cơ bản, phụ cấp và năng suất \n III+IV', 'rowspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; color: red;'},
            # Hoàn ứng, trả bù/ thu hồi
            {'name': 'Tạm ứng/ Hoàn trả tạm ứng', 'rowspan': 1, 'style': 'width:100px; text-align:center; background-color: #CCFF33; white-space:pre-line; color: #2502BA;'},
            {'name': f'Tạm ứng 2 Sinh nhật AUM {this_year}', 'rowspan': 1, 'style': 'width:100px; text-align:center; background-color: #CCFF33; white-space:pre-line; color: #2502BA;'},
            {'name': 'Thu hổi/ Hoàn trả các tháng trước mang sang', 'rowspan': 1, 'style': 'width:100px; text-align:center; background-color: #FCE4D6; white-space:pre-line; color: #2502BA;'},
            {'name': 'Trả bù tháng này(VII)', 'rowspan': 1, 'style': 'width:100px; text-align:center; background-color: #E2EFDA; white-space:pre-line; color: #2502BA;'},
            {'name': f'Số ngày phép năm {this_year} còn tồn', 'rowspan': 1, 'style': 'width:100px; text-align:center; background-color: #FFEFFF; white-space:pre-line; color: #2502BA;'},
            {'name': f'Trả bù ngày phép chưa dùng năm {this_year}', 'rowspan': 1, 'style': 'width:100px; text-align:center; background-color: #FFEFFF; white-space:pre-line; color: #2502BA;'},
            {'name': 'Tổng tiền thưởng hoặc trả bù', 'rowspan': 1,'style': 'width:100px; text-align:center; background-color: #CCFF33; white-space:pre-line; color: red;'},
            # Tiền lương chi trả
            {'name': 'Đã trả\n(tạm ứng trước Tết nguyên đán)', 'rowspan': 1, 'colspan': 1, 'style': 'color: #0000CC;'},
            {'name': f'Chi trả ngày {today}', 'rowspan': 1, 'colspan': 1, 'style': 'color: #0000CC;'},
            {'name': 'Quyết toán nghỉ việc', 'rowspan': 1, 'colspan': 1, 'style': 'color: #0000CC;'},
            {'name': 'Đã chi trả lần 2', 'rowspan': 1, 'colspan': 1, 'style': 'color: #0000CC;'},
            {'name': 'Dư nợ mang sang tháng sau', 'rowspan': 1, 'colspan': 1, 'style': 'color: #0000CC;'},
        ]

    def _get_lines(self, options, line_id=None):
        data = self._do_query(options)
        result_lines = []
        stt = 1
        lst = list([ {'name': f'{i}', 'style': 'background-color: none;'} for i in range(2,120)])
        for line in data:

            result_line = {
                'id': 1,
                'level': 1,
                'name': stt,
                'columns': lst,
                # [
                    # {'name': line['registration_number'], 'class': 'number', 'style': 'background-color: none;'},
                    # {'name': line['name'], 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': line['job_title'], 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': line['name_dep'], 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': line['work_email'], 'style': 'background-color: none;'},
                    # {'name': line['th_joined_date'], 'style': 'background-color: none;'},
                    # {'name': line['first_contract_date'], 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': line['date_start'].strftime('%d/%m/%Y') if line['date_start'] else '', 'style': 'background-color: none;'},
                    # {'name': line['date_end'].strftime('%d/%m/%Y') if line['date_end'] else '', 'style': 'background-color: none;'},
                    # {'name': (line['date_end'] - line['date_start']).days if line['date_end'] and line['date_start'] and (line['date_end'] - line['date_start']) else '', 'style': 'background-color: none;'},
                    # {'name': self.place_value(line['wage']), 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': self.place_value(line['wage'] * line['th_factor']) if line['wage'] and line['th_factor'] and line['wage'] * line['th_factor'] else '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},
                    # {'name': '', 'style': 'background-color: none;'},

                    # {'name': f'{i}', 'style': 'background-color: none;'} for i in range(100),
                # ],
            }
            result_lines.append(result_line)
            stt += 1

        return result_lines

    def _do_query(self, options):
        query = self._get_query(options)
        self._cr.execute(query)
        result = self._cr.dictfetchall()
        return result

    def _get_query(self, options):
        return f'''
                select he.registration_number, he.name,he.job_title, hd.name as name_dep, he.work_email, he.th_joined_date, he.first_contract_date,hc.name as name_contract, hc.wage, hc.date_start, hc.date_end, hc.th_factor from hr_employee he
                JOIN hr_department hd on he.department_id = hd.id
                JOIN hr_contract hc on he.contract_id = hc.id
                group by he.id, hd.id, hc.id
        '''
