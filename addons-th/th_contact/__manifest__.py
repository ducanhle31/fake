{
    'name': 'ABS Contact',
    'author': "TH Company",
    'summary': 'ABS Contact',
    'category': 'AUM Business System/ Contact',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'version': '16.0.20261126',
    'depends': [
        'contacts',
        'th_base'
    ],
    'data': [
        'data/ir_sequence.xml',
        'data/th_contact_type_data.xml',
        'security/ir.model.access.csv',
        'views/res_partner.xml',
        'views/menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            # 'th_contact/static/src/js/*',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
