# -*- coding: utf-8 -*-
{
    'name': 'ABS CRM B2B',
    'author': "AUM Company",
    'summary': 'ABS CRM B2B',
    'category': 'AUM Business System/ CRM B2B',
    'website': 'https://aum.edu.vn/',
    'version': '16.1.19052026',
    'license': 'LGPL-3',
    'depends': ['th_crm', 'form_readonly'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/th_ownership_view.xml',
        'views/crm_view.xml',
        # 'views/th_student_profile_view.xml',
        # 'views/ccs_view.xml',
        'views/menu.xml',
        'wizard/duplicate_lead_notify_view.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
