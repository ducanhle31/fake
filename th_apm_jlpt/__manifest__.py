# -*- coding: utf-8 -*-
{
    'name': 'ABS APM JLPT',
    'author': "AUM Company",
    'summary': 'ABS APM JLPT',
    'category': 'AUM Business System/ APM JLPT',
    'website': 'https://aum.edu.vn/',
    'version': '16.1.25062026',
    'license': 'LGPL-3',
    'depends': ['th_apm'],
    'application': True,

    'data': [
        'data/data.xml',
        'views/th_apm_jlpt_view.xml',
        'views/th_apm_jlpt_campaign_view.xml',
        'views/th_apm_jlpt_sale_order_view.xml',
        'views/th_apm_jlpt_product_view.xml',
        'views/th_apm_jlpt_lead_duplicate.xml',
        'views/th_apm_lead_after_sale_view.xml',
        'views/th_apm_after_sales_contact_view.xml',
        'views/th_apm_active_account_view.xml',
        'wizards/th_jlpt_check_interact_views_wizard.xml',
        'wizards/th_care_history_jlpt.xml',
        'views/menu_view.xml',
    ],

    'assets': {
        'web.assets_backend': [
            'th_apm_jlpt/static/src/**/*',
        ],
    },

    'installable': True,
}
