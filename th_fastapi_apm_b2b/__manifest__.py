# -*- coding: utf-8 -*-
{
    'name': 'ABS FastAPI APM',
    'author': "TH Company",
    'summary': 'ABS widget',
    'category': 'AUM Business System/ Odoo FastAPI',
    'description': "",
    'version': '16.0.18072026',
    'license': 'LGPL-3',
    'depends': ['th_fastapi', 'th_apm', 'queue_job'],
    'data': [
        'data/ir_cron.xml',
    ],

    'qweb': [],

    'installable': True,
    'application': True,
    'auto_install': False,
}
