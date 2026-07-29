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
import requests
from odoo import api, fields, models, _
import logging

_logger = logging.getLogger(__name__)


class ProductTemplate(models.Model):
    """Inherit the model to add fields and function"""
    _inherit = 'product.template'

    image_url = fields.Char(string='Image URL', help='Image URL hoặc Path ảnh')

    def action_update_images_from_url(self):
        """Cập nhật ảnh từ image_url nếu chưa có image_1920"""
        products = self.search([
            ('image_url', '!=', False),
            ('image_1920', '=', False)
        ], limit=10)

        for product in products:
            image_1920 = False
            url = product.image_url.strip()
            try:
                if url.startswith(('http://', 'https://')):
                    response = requests.get(url, timeout=10)
                    if 'image' in response.headers.get('Content-Type', ''):
                        image_1920 = base64.b64encode(response.content)
                    else:
                        _logger.warning("Không phải ảnh: %s", url)
                else:
                    with open(url, 'rb') as image_file:
                        image_1920 = base64.b64encode(image_file.read())
            except Exception as e:
                _logger.error("Lỗi tải ảnh [%s]: %s", url, e)

            if image_1920:
                product.write({'image_1920': image_1920})
                _logger.info("Cập nhật ảnh cho sản phẩm ID %s", product.id)
