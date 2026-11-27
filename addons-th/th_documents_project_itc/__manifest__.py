# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'ABS Documents - Projects ITC',
    'version': '16.0.250324',
    'category': 'AUM Business System/Documents ITC',
    'summary': 'Project from documents',
    'description': """
Add the ability to create invoices from the document module.
""",
    'website': ' ',
    'depends': ['documents', 'th_project_itc'],
    'data': [
        'data/documents_project_data.xml',
        'views/documents_views.xml',
        'views/project_views.xml',
        # 'views/templates.xml',
    ],
    'auto_install': True,
    'license': 'OEEL-1',
    'post_init_hook': '_documents_project_post_init',
}
