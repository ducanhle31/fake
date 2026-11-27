# -*- coding: utf-8 -*-
{
    'name': "Readonly User Access",
    'version': '16.0.050725',
    'category': 'Custom/Custom',
    'summary': """Grant read-only access to users""",
    'description': """This module helps you to grant read-only
     access to selected users.""",
    'author': 'AUM',
    'depends': ['base'],
    'data': [
        'security/odoo_readonly_user_groups.xml',
    ],
    'license': "LGPL-3",
    'installable': True,
    'auto_install': False,
    'application': False,
}
