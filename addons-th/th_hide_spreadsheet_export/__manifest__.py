{
    'name': 'Hide Spreadsheet Export Button',
    'version': '16.0.291025',
    'depends': ['web', 'spreadsheet_edition'],
    'assets': {
        'web.assets_backend': [
            'th_hide_spreadsheet_export/static/src/xml/hide_spreadsheet_export.xml',
        ],
    },
    'auto_install': True,
    'installable': True, 
}
