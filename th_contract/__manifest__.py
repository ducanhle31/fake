{
    'name': 'ABS Contract',
    'author': "TH Company",
    'summary': 'ABS Contract',
    'category': 'AUM Business System/ Contract',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'hr_contract',
        'th_employee',
    ],
    'data': [
        'data/th_contract_type_data.xml',
        'data/th_template_contract.xml',
        'views/th_contract_views.xml',
        'views/th_employee_contract_button.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
