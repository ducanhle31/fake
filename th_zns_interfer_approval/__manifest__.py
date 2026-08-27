{
    'name': 'ABS ZNS Interfer Approvals',
    'version': '16.0.10072026',
    'category': 'AUM Business System/ ZNS Interfer Approvals',
    'summary': 'ZNS Interfer Approvals',
    'author': 'AUM Company',
    'website': 'https://aum.edu.vn/',
    'depends': ['th_zns', 'th_custom_approvals'],
    'data': [
        'security/ir.model.access.csv',
        'views/th_zns_wallet.xml',    
        'views/approval_request.xml',    
        'views/approval_category.xml',    
    ],
    'installable': True,
    'auto_install': True,
    'license': 'OEEL-1',
}
