{
    'name': 'ABS Custom Fields',
    'author': "TH Company",
    'summary': 'ABS Custom Fields',
    'category': 'AUM Business System/ Custom Fields',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'th_base',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/custom_filter_fields_view.xml',
        'views/custom_groupby_fields_view.xml',
        'views/menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'th_custom_fields/static/src/**/*',
        ],
    },
    'installable': True,
    'auto_install': False,
}
