# -*- coding: utf-8 -*-
{
    'name': 'ABS APM OME',
    'author': "AUM Company",
    'summary': 'ABS APM OME',
    'category': 'AUM Business System/ APM OME',
    'website': 'https://aum.edu.vn/',
    'version': '16.1.28052026',
    'license': 'LGPL-3',
    'depends': ['base', 'th_apm'],
    'application': True,
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/th_apm_lead_view.xml',
        'views/th_apm_campaign_view.xml',
        'views/th_apm_active_account_view.xml',
        'views/th_apm_after_sales_contact_view.xml',
        'views/th_apm_lead_after_sale_view.xml',
        'views/th_apm_ome_sale_order_view.xml',
        'views/th_apm_product_view.xml',
        'wizard/th_check_interact_views_wizard.xml',
        'views/menu_view.xml',
    ],
    'installable': True,
    'assets': {
        'web.assets_backend': [
            'th_apm_ome/static/src/**/*',
            'th_apm_ome/static/src/css/hidden_menu.css',
        ],
    },
}
