{
    'name': 'Payment Gateway Integration',
    'author': "AUM Company",
    'summary': 'Payment Gateway Integration',
    'category': 'AUM Business System/ Payment Gateway',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'version': '16.0.09072026',
    'depends': [
        'th_srm',
        'th_payment_gateway',
        'queue_job',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/th_tuition_period.xml',
        'views/th_tuition_ticket.xml',
        'views/th_account_move_views.xml',
        'views/th_account_journal_views.xml',
        'views/th_res_config_settings_view.xml',
    ],
    'assets': {
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
