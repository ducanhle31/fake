# -*- coding: utf-8 -*-
{
    'name': 'ABS FastAPI Ecommerce',
    'author': "TH Company",
    'summary': 'ABS widget',
    'category': 'AUM Business System/ Odoo FastAPI',
    "website": "https://github.com/OCA/rest-framework",
    "version": "16.0.0.1.260325.1",
    'license': 'LGPL-3',
    'depends': ['th_fastapi','th_crm','th_apm','th_finance'],
    'data': [
        'views/th_api_server_view.xml'
    ],

    'qweb': [],

    'installable': True,
    'application': True,
    'auto_install': False,
}
