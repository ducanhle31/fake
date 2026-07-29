# -*- coding: utf-8 -*-
{
    'name': 'ABS FastAPI CRM-B2B',
    'author': "TH Company",
    'summary': 'ABS widget',
    'category': 'AUM Business System/ Odoo FastAPI',
    'description': "",
    "website": "https://github.com/OCA/rest-framework",
    "version": "16.0.0.1.161225.1",
    'license': 'LGPL-3',
    'depends': ['th_fastapi', 'th_crm','th_pms_interfer_crm','queue_job'],
    'data': [
        'data/ir_cron.xml',
    ],
    'qweb': [],
    'installable': True,
    'application': True,
    'auto_install': False,
}
