# -*- coding: utf-8 -*-
{
    'name': "ABS Payroll",

    'summary': """
        Tính lương với thông tin tự động liên kết từ Quản lý nhân sự""",

    'description': """
        Module tính lương tích hợp với hệ thống quản lý nhân sự
    """,

    'author': "TH Company",
    'website': "https://aum.edu.vn/",

    'category': 'AUM Business System/Payroll',
    'version': '16.0.1.0.0',

    # any module necessary for this one to work correctly
    'depends': ['hr_payroll', 'th_contract', 'th_work_leave'],

    # always loaded
    'data': [
        'data/th_according_to_department_template.xml',
        'data/th_mail_template.xml',
        'data/template.xml',
        'data/th_work_entry_type_data.xml',
        'data/th_salary_rule_category_data.xml',
        'data/th_salary_rule_data.xml',
        'security/th_payroll_security.xml',
        'security/ir.model.access.csv',
        'data/hr_payslip_input_type_data.xml',
        'views/th_payslip_views.xml',
        'views/hr_payslip_run_views.xml',
        'views/hr_work_entry_type_views.xml',
        'views/th_input_data_views.xml',
        'views/th_salary_history_views.xml',
        'views/hr_contract_views.xml',
        'views/res_config_settings.xml',
        'views/th_payslip_complaint_views.xml',
        'views/hr_department_views.xml',
        'views/th_payroll_mail_sent_views.xml',
        'views/th_hide_payroll_menu.xml',
        'views/th_rank_code_views.xml',
        'views/th_employee_views.xml',
        'wizard/hr_payroll_edit_payslip_lines_wizard_views.xml',
        'wizard/th_input_data_wizard_view.xml',
        'wizard/th_payslip_complaint_wizard_view.xml',
        'report/th_export_payroll_report_views.xml',
        'views/menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'th_payroll/static/src/xml/th_input_data_templates.xml',
            'th_payroll/static/src/js/th_input_data_list_view.js',

        ],
    },

    'installable': True,
    'application': True,
    'auto_install': False,
    'post_init_hook': 'post_init_hook',
}
