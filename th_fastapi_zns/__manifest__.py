# -*- coding: utf-8 -*-
{
    'name': 'ABS FastAPI ZNS',
    'author': "TH Company",
    'summary': 'ABS widget',
    'category': 'AUM Business System/ Odoo FastAPI',
    'description': "",
    "version": "16.0.09072026",
    'license': 'LGPL-3',
    'depends': ['th_fastapi', 'th_zns_interfer_srm'],
    'data': [
        "views/th_zns_campaign.xml",
        "views/th_learning_ticket.xml",
        "views/th_tuition_ticket.xml",
    ],

    'qweb': [],

    'installable': True,
    'application': True,
    'auto_install': False,
}
