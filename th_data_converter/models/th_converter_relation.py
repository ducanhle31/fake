# -*- coding: utf-8 -*-
from odoo import models, fields


class ThConverterRelation(models.Model):
    _name = 'th.converter.relation'
    _description = 'Quan hệ ID chuyển đổi'
    _order = 'id desc'

    mapping_id = fields.Many2one(
        comodel_name='th.converter.mapping',
        string='Cấu hình Mapping',
        required=True,
        ondelete='cascade',
        index=True,
    )
    th_source_id = fields.Integer(
        string='ID nguồn',
        required=True,
        index=True,
    )
    th_target_id = fields.Integer(
        string='ID đích',
        required=True,
        index=True,
    )
    log_ids = fields.One2many(
        comodel_name='th.converter.log',
        inverse_name='relation_id',
        string='Nhật ký chuyển đổi',
        help='Lịch sử các lần chuyển đổi của bản ghi này.',
    )

    _sql_constraints = [
        ('uniq_mapping_source', 'unique(mapping_id, th_source_id)', 'Quan hệ ID nguồn cho mỗi cấu hình mapping phải là duy nhất!')
    ]

    def action_open_source_record(self):
        """Mở bản ghi nguồn trong cửa sổ popup."""
        self.ensure_one()
        source_model = self.mapping_id.th_source_model_id.model
        if not source_model or not self.th_source_id:
            return {}
        return {
            'type': 'ir.actions.act_window',
            'res_model': source_model,
            'res_id': self.th_source_id,
            'view_mode': 'form',
            'target': 'new',
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def action_open_target_record(self):
        """Mở bản ghi đích trong cửa sổ popup."""
        self.ensure_one()
        target_model = self.mapping_id.th_target_model_id.model
        if not target_model or not self.th_target_id:
            return {}
        return {
            'type': 'ir.actions.act_window',
            'res_model': target_model,
            'res_id': self.th_target_id,
            'view_mode': 'form',
            'target': 'new',
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def action_view_logs(self):
        """Mở danh sách nhật ký chuyển đổi của riêng bản ghi này."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nhật ký chuyển đổi - ID %s' % self.th_source_id,
            'res_model': 'th.converter.log',
            'view_mode': 'tree,form',
            'domain': [
                ('mapping_id', '=', self.mapping_id.id),
                ('th_source_id', '=', self.th_source_id)
            ],
            'context': {
                'default_mapping_id': self.mapping_id.id,
                'default_th_source_id': self.th_source_id
            },
        }
        
    
