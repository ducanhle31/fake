# -*- coding: utf-8 -*-
{
    'name': 'ABS APM eIELTS',
    'author': "AUM Company",
    'summary': 'ABS APM eIELTS',
    'category': 'AUM Business System/ APM eIELTS',
    'website': 'https://aum.edu.vn/',
    'version': '16.1.28052026',
    'license': 'LGPL-3',
    'depends': ['base', 'th_apm'],
    'application': True,

    'data': [
        'data/data.xml',
        'security/ir.model.access.csv',
        'views/th_apm_ielts_view.xml',
        'views/th_apm_campaign_view.xml',
        'views/th_apm_ielts_sale_order_view.xml',
        'views/th_apm_product_ielts_view.xml',
        'views/th_apm_lead_after_sale_view.xml',
        'views/th_apm_active_account_view.xml',
        'views/th_apm_after_sales_contact_view.xml',
        'wizards/th_ielts_check_interact_views_wizard.xml',
        'wizards/th_care_history_ielts.xml',
        'views/th_apm_ielts_lead_duplicate.xml',

        'views/menu_view.xml',
    ],
    
    'assets': {
        'web.assets_backend': [
            'th_apm_ielts/static/src/**/*',
        ],
    },
    
    'installable': True,
}
