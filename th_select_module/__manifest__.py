# -*- coding: utf-8 -*-
{
    'name': "Sale Order Module",
    'summary': """Sale Order Module""",
    'category': 'AUM Business System/ Setup Parameters',
    'description': """Long description of module's purpose""",
    'author': "ABS",
    'website': "http://www.yourcompany.com",
    'version': '16.0.07032026',
    'depends': ['th_setup_parameters',
                'th_base',
                'th_finance',
                'sale_management',
                'account',
                ],
    'data': [
        'security/ir.model.access.csv',
        'data/data_move_line.xml',
        'views/th_sale_order.xml',
        'views/th_account_move.xml',
        'views/sale_order_cancel.xml',
        'views/account_payment.xml',
        'views/account_journal_views.xml',
        'views/th_receipt_matrix.xml',
        'views/th_account_move_line.xml',
        'views/th_receipt_expenditure_book_views.xml',
        'wizard/th_create_out_refund_invoice.xml',
        'views/product_template_views.xml',
        'views/th_tax_configuration_views.xml',
        'wizard/th_split_receipt_book_view.xml',
        'views/menus.xml',
    ],
    'auto_install': True,
    'assets': {

    },
    'license': 'LGPL-3',
    'application': False,
    'external_dependencies': {
        "python": [
            "mailmerge",
        ],
    },
}
