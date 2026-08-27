# -*- coding: utf-8 -*-
{
    'name': 'Hồ sơ',
    'author': "AUM Company",
    'summary': 'Hồ sơ',
    'category': 'AUM Business System/ Hồ sơ',
    'website': 'https://aum.edu.vn/',
    'version': '16.0.07072026',
    'license': 'LGPL-3',
    'depends': [
            'base',
            'mail',
            'th_setup_parameters',
            'th_select_module',
        ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/th_student_profile_view.xml',
        'views/th_profile_handover_session_view.xml',
        'views/th_calling_status.xml',
        'views/profile_batch_view.xml',
        'views/menus.xml',
        'data/mail_activity_type_data.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
