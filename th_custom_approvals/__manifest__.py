# -*- coding: utf-8 -*-
{
    'name': 'CE Phê duyệt (Sambala)',
    'author': 'TH Company',
    'summary': 'Phê duyệt tự custom cho CE',
    'category': 'Phê duyệt',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'version': '16.0.13072026',
    'depends': ['mail', 'hr', 'product'],
    'data': [
        'security/approval_security.xml',
        'security/ir.model.access.csv',
        'data/th_custom_approval_category_data.xml',
        'data/mail_activity_type_data.xml',
        'data/ir_cron_data.xml',
        'views/th_approval_sector_views.xml',
        'views/th_custom_approval_category_views.xml',
        'views/th_custom_approval_request_views.xml',
        'views/th_custom_approval_approver_views.xml',
        'views/th_custom_approval_product_line_views.xml',
        'views/res_users_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'mail.assets_messaging': [
            'th_custom_approvals/static/src/models/*.js',
        ],
        'mail.assets_discuss_public': [
            'th_custom_approvals/static/src/components/*/*',
        ],
        'web.assets_backend': [
            'th_custom_approvals/static/src/backend_components/*/*',
            'th_custom_approvals/static/src/components/*/*',
            'th_custom_approvals/static/src/xml/*.xml',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
