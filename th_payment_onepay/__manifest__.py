{
    'name': 'Payment OnePay',
    'author': "AUM Company",
    'summary': 'Payment Gateway using OnePay',
    'category': 'AUM Business System/ Payment Gateway',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'version': '16.0.18092025',
    'depends': [
        'th_payment_integration',
        'th_fastapi_payment',
    ],
    'external_dependencies': {
        'python': ['unidecode'],
    },
    'data': [
    ],
    'assets': {
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
