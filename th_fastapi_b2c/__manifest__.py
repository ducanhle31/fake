# -*- coding: utf-8 -*-
{
    'name': 'ABS FastAPI B2C',
    'author': "TH Company",
    'summary': 'ABS widget',
    'category': 'AUM Business System/ Odoo FastAPI',
    'description': "",
    "website": "https://github.com/OCA/rest-framework",
    "version": "16.0.0.1.161225.1",
    'license': 'LGPL-3',
    'depends': ['th_fastapi', 'th_srm', 'th_fastapi_srm_b2b'],
    'data': [
        "views/th_srm_tuition_view.xml"
    ],
    'qweb': [],
    'installable': True,
    'application': True,
    'auto_install': False,
}
