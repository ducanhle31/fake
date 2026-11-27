{
    'name': 'TH Mass Mailing Custom',
    'version': '16.1.04032026',
    'category': 'Marketing',
    'summary': 'Customization for Mass Mailing module with Team configuration',
    'description': """
        This module extends the base Mass Mailing module to add a custom
        "Mailing Team" configuration.
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'depends': ['mass_mailing', 'mail', 'th_apm','th_crm','th_srm','th_prm'],
    'data': [
        'data/icon_data.xml',
        'data/th_cron_data.xml',
        'security/th_access_groups.xml',
        'security/th_limited_groups.xml',
        'security/th_template_groups.xml',
        'security/th_role_groups.xml',

        'security/ir.model.access.csv',
        'views/th_mailing_team_views.xml',
        'views/th_mailing_mailing_views.xml',
        'views/th_mailing_list_views.xml',
        'views/th_ownership_unit_views.xml',
        'views/th_utm_stage_views.xml',
        'views/th_utm_campaign_views.xml',
        'views/th_mailing_contact_views.xml',
        'wizard/wizard_create_mailing_list_views.xml',
        'wizard/th_reject_reason_wizard.xml',
        'wizard/th_mailing_schedule_wizard_view.xml',
        'views/menu.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
