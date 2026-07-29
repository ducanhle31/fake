# -*- coding: utf-8 -*-
{
    'name': 'ABS Project',
    'author': "TH Company",
    'summary': 'ABS Project',
    'version': '16.0.08102024',
    'category': 'AUM Business System/ Project',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'project',
        'base',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/project_task_view.xml',
        'wizard/convert_to_task_wizard_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}