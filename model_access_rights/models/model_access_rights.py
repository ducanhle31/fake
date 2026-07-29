# -*- coding: utf-8 -*-
"""This model is used to detect, which all options want to hide from the
    specified group and model"""
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2023-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Techno Solutions(<https://www.cybrosys.com>)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################
from odoo import api, fields, models, _, tools


class ModelAccessRights(models.Model):
    """This class is used to detect, which all options want to hide from the
    specified group and model"""
    _name = 'access.right'
    _inherit = 'mail.thread'
    _description = 'Manage Modules Access Control'
    _rec_name = 'model_id'

    model_id = fields.Many2one('ir.model', ondelete='cascade', required=True, index=True,
                               help="select the model")
    groups_id = fields.Many2one('res.groups', required=True, index=True,
                                help="select the group")
    is_delete = fields.Boolean(string="Delete", help="hide the delete option")
    is_export = fields.Boolean(string="Export",
                               help="hide the 'Export All'"
                                    " option from list view")
    is_create_or_update = fields.Boolean(string="Create/Update",
                                         help="hide the create option from list"
                                              " as well as form view")
    is_archive = fields.Boolean(string="Archive/UnArchive",
                                help="hide the archive option")

    @api.model
    @tools.ormcache()
    def hide_buttons(self):
        """This function contains a query that detects which all options want
        to hide, in which model,and to which user groups. Results are cached."""
        access_right_rec = self.sudo().search_read([], ['model_id', 'is_delete',
                                                        'is_export',
                                                        'is_create_or_update',
                                                        'is_archive',
                                                        'groups_id'])
        model_ids = [rec['model_id'][0] for rec in access_right_rec]
        group_ids = [rec['groups_id'][0] for rec in access_right_rec]
        
        # truy vấn cho tất cả model
        models = {model.id: model.model for model in self.env['ir.model'].sudo().browse(model_ids)}

        # Truy vấn một lần cho tất cả groups
        group_data = self.env['ir.model.data'].sudo().search_read([
            ('model', '=', 'res.groups'),
            ('res_id', 'in', group_ids)
        ], ['res_id', 'name', 'module'])
        group_info = {data['res_id']: (data['name'], data['module']) for data in group_data}

                
        # Cập nhật thông tin
        for dic in access_right_rec:
            model_id = dic['model_id'][0]
            group_id = dic['groups_id'][0]
            group_name, module_name = group_info.get(group_id, ('', ''))
            dic.update({
                'model': models.get(model_id, ''),
                'group_name': group_name,
                'module': module_name
            })
        return access_right_rec
    
    @api.model
    def create(self, vals):
        res = super().create(vals)
        self._clear_access_rights_cache()
        return res
    
    def write(self, vals):
        res = super().write(vals)
        self._clear_access_rights_cache()
        return res
    
    def unlink(self):
        res = super().unlink()
        self._clear_access_rights_cache()
        return res

    @api.model
    def _clear_access_rights_cache(self):
        """Clear the cache when a record is created, written, or deleted."""
        self.hide_buttons.clear_cache(self)
        
