# -*- coding: utf-8 -*-
{
    'name': 'ABS APM HSK',
    'author': "AUM Company",
    'summary': 'ABS APM HSK',
    'category': 'AUM Business System/ APM HSK',
    'website': 'https://aum.edu.vn/',
    'version': '16.1.28052026',
    'license': 'LGPL-3',
    'depends': ['th_apm'],
    'application': True,

    'data': [
        'data/data.xml',
        'security/ir.model.access.csv',
        'views/th_apm_hsk_view.xml',
        'views/th_apm_hsk_campaign_view.xml',
        'views/th_apm_hsk_sale_order_view.xml',
        'views/th_apm_hsk_product_view.xml',
        'views/th_apm_lead_after_sale_view.xml',
        'views/th_apm_active_account_view.xml',
        'views/th_apm_after_sales_contact_view.xml',
        'views/th_apm_hsk_lead_duplicate.xml',
        'wizards/th_hsk_check_interact_views_wizard.xml',
        'wizards/th_care_history_hsk.xml',

        'views/th_menu_hsk_view.xml',
    ],
    
    'assets': {
        'web.assets_backend': [
            'th_apm_hsk/static/src/**/*',
        ],
    },


    'installable': True,
}
