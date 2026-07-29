{
    'name': 'ABS CRM Livechat',
    'author': "TH Company",
    'summary': 'ABS CRM Livechat',
    'category': 'AUM Business System/ Crm Livechat',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'crm_livechat',
        "mail",
        'th_setup_parameters',
        'web_domain_field',
    ],
    'data': [
        'views/chat_bot_script_step.xml',
        'views/im_livechat_channel_views.xml',
        'views/chatbot_script_views.xml'
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'assets': {
        'web.assets_backend': [
        ],
        'im_livechat.assets_public_livechat': [
            'th_crm_livechat/static/src/public_models/*.js',
        ],
        'web.assets_frontend': [
        ],
    },
}
