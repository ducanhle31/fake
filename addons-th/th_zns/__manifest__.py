{
    'name': 'ABS ZNS',
    'author': "TH Company",
    'summary': 'ABS ZNS',
    'category': 'AUM Business System/ ZNS',
    'website': 'https://aum.edu.vn/',
    'version': '16.0.01042026',
    'license': 'LGPL-3',
    'depends': [
        'base', 'mail', 'form_readonly'
    ],
    'data': [
        'security/th_zns_security.xml',
        'security/ir.model.access.csv',
        'views/th_zns_param.xml',
        'views/th_zns_config_param.xml',
        'views/th_zns_team.xml',
        'views/th_zalo_account.xml',
        'views/th_zns_template.xml',
        'views/th_zns_wallet.xml',
        'views/th_zns_campaign.xml',
        'views/res_config_setting_view.xml',
        'views/th_zns_template_price_rule.xml',
        'views/th_zns_recipient.xml',
        'wizard/th_reason_refuse_wizard.xml',
        'views/menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'th_zns/static/src/components/**/*.js',
            'th_zns/static/src/components/**/*.xml',
            'th_zns/static/src/components/**/*.css',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
