# -*- coding: utf-8 -*-
{
    'name': 'ABS Feedback',
    'author': "TH Company",
    'summary': 'ABS Feedback',
    'category': 'AUM Business System/ Feedback',
    'description': "",
    "version": "16.0.20261112",
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'th_setup_parameters',
        'sale',
    ],

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/16.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'version': '16.0.150825',
    'installable': True,
    'application': True,
    'data': [
        'security/ir.model.access.csv',
        'security/feedback_security.xml',
        'views/th_feedback_ticket_dashboard_view.xml',
        'views/th_feedback_ticket_view.xml',
        'views/th_feedback_option_error_view.xml',
        'views/th_feedback_option_category_view.xml',
        'views/th_feedback_option_partner_view.xml',
        'views/th_feedback_option_stage_view.xml',
        'views/th_feedback_option_team_view.xml',
        'views/th_feedback_option_position_view.xml',
        'views/th_feedback_transfer_view.xml',
        'views/th_sla_policy_view.xml',
        'views/menu.xml',
    ],
}
