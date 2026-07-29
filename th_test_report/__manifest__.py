{
    'name': "ABS Test Report",
    'author': "AUM",
    'summary': "Report dashboard from Open Project",
    'description': "Module hiển thị báo cáo",
    'category': 'AUM Business System',
    'version': '1.0',
    'license': 'AGPL-3',
    'depends': ['base'],
    'data': [
        'views/menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'th_test_report/static/src/**/*.js',
            'th_test_report/static/src/**/*.xml',
            'th_test_report/static/src/**/*.css',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
