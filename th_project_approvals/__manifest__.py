# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'ABS Project Approvals',
    'author': "TH Company",
    'summary': 'ABS Project Approvals',
    'category': 'AUM Business System/ Project Approvals',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    "version": "16.0.10072026",
    'description': 'Bridge created to convert tickets to tasks and tasks to tickets',
    'depends': ['th_custom_approvals', 'project', 'th_project_itc'],
    'data': [
        'data/th_project_approvals_mail_template_data.xml',
        'security/ir.model.access.csv',
        'views/approval_view.xml',
        'wizard/approval_convert_to_task_wizard_views.xml',
    ],
    'installable': True,
    'auto_install': True,
    'license': 'OEEL-1',
}
