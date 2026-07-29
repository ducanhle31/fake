{
    'name': 'Payment Vietcombank',
    'author': "AUM Company",
    'summary': 'Payment Gateway using Vietcombank',
    'category': 'AUM Business System/ Payment Gateway',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'version': '16.0.22112025',
    'depends': [
        'th_payment_integration',
        'th_fastapi',
    ],
    'external_dependencies': {
        'python': ['unidecode'],
    },
    'data': [
        "security/ir.model.access.csv",
        "views/th_payment_gateway.xml",
        "views/th_vcb_va_config_views.xml",
    ],
    'assets': {
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
