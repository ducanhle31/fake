# -*- coding: utf-8 -*-
{
    'name': 'ABS FastAPI B2C',
    'author': "TH Company",
    'summary': 'ABS widget',
    'category': 'AUM Business System/ Odoo FastAPI',
    'description': "",
    "website": "https://github.com/OCA/rest-framework",
    'version': '16.1.20260922',
    'license': 'LGPL-3',
    'depends': ['th_fastapi', 'th_srm', 'th_fastapi_srm_b2b', 'th_payment_integration'],
    'data': [
        "data/ir_config_parameter.xml",
        "views/th_srm_tuition_view.xml",
        "views/th_b2c_res_config_settings.xml"
    ],
    'qweb': [],
    'installable': True,
    'application': True,
    'auto_install': False,
}
