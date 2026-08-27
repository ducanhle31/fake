# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'ABS Project Helpdesk',
    'author': "TH Company",
    'summary': 'ABS Project Helpdesk',
    'category': 'AUM Business System/ Project Helpdesk',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    "version": "16.0.16072026",
    'description': 'Bridge created to convert tickets to tasks and tasks to tickets',
    'depends': ['project', 'th_helpdesk_ce', 'th_project_itc'],
    'data': [
        'data/th_mail_template_data.xml',
        'security/ir.model.access.csv',
        'views/helpdesk_ticket_view.xml',
        'wizard/helpdesk_ticket_convert_to_task_wizard_views.xml',

    ],
    'installable': True,
    'auto_install': True,
    'license': 'OEEL-1',
}
