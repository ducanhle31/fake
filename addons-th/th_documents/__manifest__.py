{
    'name': 'ABS Documents',
    'author': "TH Company",
    'summary': 'ABS Documents',
    'version': '16.0.260924',
    'category': 'AUM Business System/ Documents',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'documents',
        'documents_spreadsheet',
    ],
    'data': [
        # 'security/th_security.xml',
        'views/th_menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            # 'th_documents/static/src/js/th_attachment.js',
            # 'th_documents/static/src/scss/th_documents.scss',
            # 'th_documents/static/src/xml/view_button_help.xml',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
