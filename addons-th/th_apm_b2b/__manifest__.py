# -*- coding: utf-8 -*-
{
    'name': 'ABS APM B2B',
    'author': "AUM Company",
    'summary': 'ABS APM B2B',
    'category': 'AUM Business System/ APM B2B',
    'website': 'https://aum.edu.vn/',
    'version': '16.0.20261106',
    'license': 'LGPL-3',
    'depends': ['th_apm', 'form_readonly'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/th_apm_b2b_view.xml',
        'views/th_ownership_apm_view.xml',
        'views/th_apm_b2b_sale_order.xml',
        'views/th_level_b2b_view.xml',
        'views/res_partner_b2b.xml',
        'views/apm_b2b_menu.xml',


    ],
    # 'assets': {
    #     'web.assets_backend': [
    #         'th_apm_b2b/static/src/js/th_composer_apm_view.js',
    #     ],
    # },
    'installable': True,
    'application': True,
    'auto_install': False,
}
