# -*- coding: utf-8 -*-
{'name': 'ABS APM VSTEP',
    'author': "AUM Company",
    'summary': 'ABS APM VSTEP',
    'category': 'AUM Business System/ APM VSTEP',
    'website': 'https://aum.edu.vn/',
    'version': '16.1.20260922',
    'license': 'LGPL-3',
    'depends': ['base', 'th_apm'],
    'application': True,
    # always loaded
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/th_apm_lead_view.xml',
        'views/th_apm_campaign_view.xml',
        'views/th_apm_after_sales_contact_view.xml',
        'views/th_apm_active_account_view.xml',
        'views/th_apm_lead_after_sale_view.xml',
        'views/th_apm_vstep_sale_order_view.xml',
        'views/th_apm_product_vstep_view.xml',
        'wizards/th_vstep_check_interact_views_wizard.xml',
        'views/th_apm_vstep_lead_duplicate.xml',
        'wizards/th_care_history_vstep.xml',
        'views/menu_view.xml',
    ],
    'installable': True,
    'assets': {
        'web.assets_backend': [
            'th_apm_vstep/static/src/**/*',
            'th_apm_vstep/static/src/css/hidden_menu.css',
        ],
    },
}
