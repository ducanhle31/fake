# -*- coding: utf-8 -*-
{
    'name': 'ABS Data Converter',
    'author': 'TH Company',
    'summary': 'Chuyển đổi dữ liệu',
    'version': '16.0.10072026',
    'category': 'AUM Business System',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'th_base',
        'queue_job',
        'rating',
    ],
    'data': [
        'security/res_groups.xml',
        'data/ir_cron.xml',
        'security/ir.model.access.csv',
        'views/th_converter_log_view.xml',
        'views/th_converter_relation_view.xml',
        'wizard/th_converter_field_map_wizard_view.xml',
        'wizard/th_data_converter_export_wizard_view.xml',
        'views/th_converter_child_field_map_view.xml',
        'views/th_converter_mapping_view.xml',
        'views/th_data_converter_view.xml',
        'views/menu.xml',

    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
