# -*- coding: utf-8 -*-
{
    'name': 'ABS Cron Job',
    'author': "TH Company",
    'summary': 'ABS Cron Job',
    'version': '16.0.260924',
    'category': 'AUM Business System/ Cron Job',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'queue_job',
    ],
    'data': [
        'data/cron.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
