{
    'name': 'ABS Helpdesk',
    'author': "TH Company",
    'summary': 'ABS Helpdesk',
    'version': '16.0.01042026',
    'category': 'AUM Business System/ Helpdesk',
    'website': 'https://aum.edu.vn/',
    'description': "",
    'license': 'LGPL-3',
    'depends': [
        'base',
        'helpdesk',
        'mail',
        'th_setup_parameters',
        'th_maintenance'
    ],
    'data': [
        'security/helpdesk_security.xml',
        'security/ir.model.access.csv',
        'report/th_helpdesk_reports.xml',
        'report/th_helpdesk_template.xml',
        'wizard/transit_to_maintenance_wizard.xml',
        'views/helpdesk_ticket.xml',
        'views/help_category.xml',
        'views/helpdesk_rating.xml',
        'views/helpdesk_stage.xml',
        'views/helpdesk_team_form_view.xml',
        'views/helpdesk_ticket_analysis.xml',
        'views/x_transferred_view.xml',
        'views/x_sla_deadline_view.xml',
        'views/help_provider_units_view.xml',
        'views/helpdesk_views.xml',
        'views/helpdesk_category_views.xml',
        'views/th_support_area_views.xml',
        'views/th_category_characteristic_views.xml'
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'assets': {
        'web.assets_backend': [
            'th_helpdesk/static/src/scss/helpdesk.scss',
            'th_helpdesk/static/src/js/helpdesk_dashboard.js',
        ],
    }
}
