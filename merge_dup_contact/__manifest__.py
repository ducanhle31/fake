# -*- coding: utf-8 -*-
{
    'name': "Merge duplicated contacts",
    'summary': """Merge duplicated contacts""",
    'description': """Merge duplicated contacts""",
    'author': "NKC",
    'website': "http://www.yourcompany.com",
    'version': '0.1.28022025',
    'application': True,
    'depends': [
        'base',
        'contacts',
        'queue_job',
    ],
    'data': [
        'views/contact.xml',
        'security/ir.model.access.csv',
    ],
    'license': 'LGPL-3',
}
