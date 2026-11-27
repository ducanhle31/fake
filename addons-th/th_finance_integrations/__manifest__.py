# -*- coding: utf-8 -*-
{
    'name': "ABS Finance Integrations",
    'summary': """Module Kế Toán Tích Hợp""",
    'description': """Module Kế Toán Tích Hợp Mở Rộng Các Tính Năng (Sao Kê,...) Với Các Module Ngoài Như CRM, SRM,...""",
    'author': "AUM ITC",
    'category': 'AUM Business System/ Finance',
    'website': 'https://aum.edu.vn/',
    'version': '16.0.20260824',
    'license': 'LGPL-3',
    'depends': [
        "th_finance",
        "th_crm",
        "th_srm",
        "th_apm"
    ],
    'data': [
        'security/ir.model.access.csv',
        'template/th_preview_accounting_report.xml',
        'views/th_account_statement_views.xml',
        # 'views/th_account_move_line.xml',
        'views/th_hand_over_money.xml',
        'views/th_revenue_allocation.xml',
        'views/th_receipt_expenditure_book_views.xml',
        'views/crm_lead.xml',
        'views/th_account_move_line.xml',
        'views/menus.xml',
        'wizard/th_account_statement_split_views.xml',
        'wizard/th_receipt_export_views.xml',
        'wizard/th_accounting_export_views.xml',
        'wizard/th_revenue_select_wizard_view.xml',
        'wizard/th_revenue_handover_wizard_view.xml'
    ],

    'installable': True,
    'application': True,
    'auto_install': False,
}
