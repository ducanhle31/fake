# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2019-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Mohammed Shahil MP @cybrosys(odoo@cybrosys.com)
#
#    You can modify it under the terms of the GNU AFFERO
#    GENERAL PUBLIC LICENSE (AGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU AFFERO GENERAL PUBLIC LICENSE (AGPL v3) for more details.
#
#    You should have received a copy of the GNU AFFERO GENERAL PUBLIC LICENSE
#    (AGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################
import base64
import binascii
import tempfile
import certifi
import requests
import urllib3
import openpyxl
from io import BytesIO
import re
from odoo.exceptions import ValidationError
from odoo import models, fields, _
import logging
_logger = logging.getLogger(__name__)

def map_detailed_type(value):
    mapping = {
        'Hàng hóa': 'product',
        'Dịch vụ': 'service',
        'Tiêu dùng': 'consu',
        'product': 'product',
        'service': 'service',
        'consu': 'consu'
    }
    return mapping.get(value.strip(), 'product')  # default fallback


class ProductImport(models.Model):
    """Model to import the product"""
    _name = 'th.product.import'
    _description = 'Product Import'

    file = fields.Binary(string="Upload File")
    file_name = fields.Char(string="File Name")
    option = fields.Selection([('csv', 'CSV'), ('xlsx', 'XLSX')],
                              default='csv')

    def import_file(self):
        """Function to import product details from csv and xlsx file """
        if self.option == 'csv':
            try:
                product_temp_data = self.env['product.template'].search([])
                file = base64.b64decode(self.file)
                file_string = file.decode('utf-8')
                file_string = file_string.split('\n')
                http = urllib3.PoolManager(cert_reqs='CERT_REQUIRED',
                                           ca_certs=certifi.where())
            except Exception:
                raise ValidationError(_("Please choose the correct file!"))
            firstline = True
            for file_item in file_string:
                if firstline:
                    firstline = False
                    continue
                product_temp = self.env['product.template'].search(
                    [('name', '=', file_item.split(",")[0])], limit=0)
                if not product_temp.id:
                    file_parts = file_item.split(",")
                    if len(file_parts) >= 5:
                        name, detailed_type, barcode, list_price, file_path_or_url = file_parts[:5]
                        product_name = {
                            'name': name,
                            'detailed_type': detailed_type,
                            'barcode': barcode,
                            'list_price': list_price,
                        }
                        if (file_path_or_url.startswith("http://") or
                                file_path_or_url.startswith("https://")):
                            image_response = http.request('GET', file_path_or_url)
                            content_type = image_response.headers.get('Content-Type', '')
                            if 'image' in content_type:
                                image_thumbnail = base64.b64encode(image_response.data)
                                product_name['image_1920'] = image_thumbnail
                            else:
                                raise ValidationError(_("URL không trỏ đến file ảnh hợp lệ"))

                        elif file_path_or_url.startswith('/home'):
                            with open(file_path_or_url, 'rb') as file:
                                data = base64.b64encode(file.read())
                                product_name['image_1920'] = data
                        product_temp_data.create(product_name)
                else:
                    raise ValidationError(
                        _("Add the product which is not available in products")
                    )
        elif self.option == 'xlsx':
            try:
                data = base64.b64decode(self.file)
                wb = openpyxl.load_workbook(BytesIO(data))
                sheet = wb.active
            except Exception as e:
                raise ValidationError(_("Không đọc được file: %s" % str(e)))

            for i, row in enumerate(sheet.iter_rows(min_row=2, values_only=True)):
                if not row or not row[0]:
                    _logger.warning("Bỏ qua dòng %s: thiếu ID", i + 1)
                    continue

                product_id = int(row[0])
                name = row[1] or ''
                image_url = row[2]
                image_1920 = False
                _logger.warning("🔍 Đọc dòng %s - ID: %s (%s)", i + 2, row[0], type(row[0]))

                product = self.env['product.template'].browse(product_id)
                if not product.exists():
                    _logger.warning("Không tìm thấy product ID %s", product_id)
                    continue

                if image_url and "http" in image_url:
                    try:
                        r = requests.get(image_url, timeout=10)
                        content_type = r.headers.get("Content-Type", "")
                        if "image" in content_type:
                            image_1920 = base64.b64encode(r.content)
                        else:
                            _logger.warning("Không phải file ảnh: %s", image_url)
                            continue
                    except Exception as e:
                        _logger.error("Lỗi tải ảnh %s: %s", image_url, e)
                        continue

                product.write({
                    'name': name,
                    'image_1920': image_1920
                })