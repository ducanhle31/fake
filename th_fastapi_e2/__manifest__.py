# -*- coding: utf-8 -*-
{
    'name': 'ABS FastAPI E2',
    'author': "TH Company",
    'summary': 'ABS widget',
    'category': 'AUM Business System/ Odoo FastAPI',
    'description': "",
    "website": "https://github.com/OCA/rest-framework",
    'version': '16.1.20260827',
    'license': 'LGPL-3',
    'depends': ['th_fastapi','th_apm'],
    'data': [
        "security/ir.model.access.csv",
        # "views/th_apm_invoice_view.xml",
    ],

    'qweb': [],

    'installable': True,
    'application': True,
    'auto_install': False,
}
