{
    'name': 'CFS',
    'author': "TH Company",
    'version': '16.1.10032026',
    'category': 'AUM Business System/ CRM',
    'license': 'LGPL-3',
    'depends': ['th_setup_parameters'],
    'data': [
        # 'security/cfs_security.xml',
        # 'security/ir.model.access.csv',
        'views/university_view_kanban.xml',
        'views/ccs_lead_view.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
