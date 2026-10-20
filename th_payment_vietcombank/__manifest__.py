{
    'name': 'Payment Vietcombank',
    'author': "AUM Company",
    'summary': 'Payment Gateway using Vietcombank',
    'category': 'AUM Business System/ Payment Gateway',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'version': '16.0.09072026',
    'depends': [
        'th_payment_integration',
        'th_fastapi',
    ],
    'data': [
        "security/ir.model.access.csv",
        "data/ir_sequence.xml",
        "views/th_payment_gateway.xml",
        "views/th_vcb_va_config_views.xml",
        "views/account_move_views.xml",
    ],
    'assets': {
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
