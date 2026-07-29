# -*- coding: utf-8 -*-
{
    'name': "ABS Zalo app ecommerce",

    'summary': """ ABS Zalo app ecommerce""",
    'category': 'AUM Business System/ Zalo ecommerce',

    'description': """
        ABS Zalo app ecommerce
    """,
    'author': "AUM",
    'website': "http://www.yourcompany.com",
    'license': 'LGPL-3',
    'version': '16.0.01.30082024',

    'depends': [
        'th_apm',
    ],

    'assets': {
        'web.assets_qweb': [],
        'web.assets_backend': [],
    },
    'data': [
        # 'data/bannerzalo_sequence.xml',
        'data/th_data_campaign.xml',
        'security/ir.model.access.csv',
    ],
    'demo': [],
    'license': 'LGPL-3',
    'application': False,
}
