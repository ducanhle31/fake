{
    'name': 'ABS Helpdesk Maintenance',
    'author': "TH Company",
    'summary': 'ABS Helpdesk',
    "version": "16.0.20261106",
    'category': 'AUM Business System/ Helpdesk',
    'website': 'https://aum.edu.vn/',
    'description': "",
    'license': 'LGPL-3',
    'depends': [
        'th_helpdesk_ce',
        'th_maintenance',
    ],
    'data': [
        'security/ir.model.access.csv',
        'wizard/transit_to_maintenance_wizard.xml'
    ],
    'installable': True,
    'auto_install': True,
    'application': True,
    'post_init_hook': 'post_init_hook',
}

