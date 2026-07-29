{
    'name': 'User Audit Log',
    'version': '16.0.06.03.25',
    'summary': 'Ghi nhận hoạt động người dùng',
    'author': 'Your Name',
    'category': 'Tools',
    'depends': ['base', 'web', 'mail', 'hr'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'wizard/user_activity_wizard.xml',
        'views/menus.xml',
    ],

    'installable': True,
    'application': True,
}
