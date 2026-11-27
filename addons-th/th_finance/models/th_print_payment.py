from odoo import models, fields, api
from odoo.exceptions import ValidationError

ones = ["", "một ", "hai ", "ba ", "bốn ", "năm ", "sáu ", "bảy ", "tám ", "chín ", "mười ", "mười một ", "mười hai ",
        "mười ba ", "mười bốn ", "mười lăm ", "mười sáu ", "mười bảy ", "mười tám ", "mười chín "]
twenties = ["", "", "hai mươi ", "ba mươi ", "bốn mươi ", "năm mươi ", "sáu mươi ", "bảy mươi ", "tám mươi ",
            "chín mươi "]
thousands = ["", "nghìn ", "triệu ", "tỷ ", "nghìn ", "triệu ", "tỷ "]


def th_num999(n, next):
    c = n % 10  # hàng đơn vị
    b = int(((n % 100) - c) / 10)  # hàng chục
    a = int(((n % 1000) - (b * 10) - c) / 100)  # hàng trăm
    t = ""
    h = ""
    if a != 0 and b == 0 and c == 0:
        t = ones[a] + "trăm "
    elif a != 0:
        t = ones[a] + "trăm "
    elif a == 0 and b == 0 and c == 0:
        t = ""
    elif a == 0 and next != '':
        t = "không trăm "
    if b == 1:
        h = ones[n % 100]
    if b == 0:
        if a > 0 and c > 0:
            h = "linh " + ones[n % 100]
        else:
            h = ones[n % 100]
    elif b > 1:
        if c == 4:
            tmp = "tư "
        elif c == 1:
            tmp = "mốt "
        else:
            tmp = ones[c]
        h = twenties[b] + tmp
    st = t + h
    return st


def th_num2word(num):
    if not isinstance(num, int):
        raise ValidationError("Số dùng để chuyển đổi thành chữ phải là số nguyên!")
    if num == 0: return 'không'
    i = 3
    n = str(num)
    word = ""
    k = 0
    while (i == 3):
        nw = n[-i:]
        n = n[:-i]
        int_nw = int(float(nw))
        if int_nw == 0:
            word = th_num999(int_nw, n) + thousands[int_nw] + word
        else:
            word = th_num999(int_nw, n) + thousands[k] + word
        if n == '':
            i += 1
        k += 1
    return word[:-1].capitalize()


def check(data):
    if data:
        return data
    else:
        return ""


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    def th_convert_num2word(self, data):
        th_convert_num2word = (th_num2word(int(abs(data))) + f' ({self.currency_id.display_name})')
        return th_convert_num2word
