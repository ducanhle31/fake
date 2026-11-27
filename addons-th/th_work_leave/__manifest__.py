# -*- coding: utf-8 -*-
{
    'name': "ABS Work Leave",

    'summary': """
        ABS Attendances""",
    'category': 'AUM Business System/ Work-leave',

    'description': """
        Long description of module's purpose
    """,
    'author': "TH",
    'website': "http://www.yourcompany.com",
    'license': 'LGPL-3',
    'version': '16.1.20261126',

    # any module necessary for this one to work correctly
    'depends': [
        'th_attendance',
        'th_time_off',
        'web_field_year_picker',
        'queue_job',
    ],

    'assets': {
        'web.assets_qweb': [
            # 'th_attendance/static/src/xml/view_button_regenerate.xml',
            # 'th_attendance/static/src/xml/view_kiosk_mode.xml',
        ],
        'web.assets_backend': [
            # 'th_attendance/static/src/js/kiosk_confirm.js',
            # 'th_attendance/static/src/js/regenerate_button.js',
        ],
    },

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'data/queue_job_data.xml',
        'data/ir_cron_data.xml',
        'data/mail_template_attendance.xml',
        'report/report.xml',
        'report/attendance_period_report_views.xml',
        'report/th_late_in_attendance_view.xml',
        'views/th_spec_att.xml',
        'views/attendance_view.xml',
        'views/res_config_settings.xml',
        'views/th_biometric_device_views.xml',
        'views/th_biometric_log_views.xml',
        'views/attendance_template.xml',
        'views/hr_leave_type_view.xml',
        'views/hr_employee.xml',
        'wizard/attendance_views.xml',
        'wizard/import_attendance_wizard_views.xml',
        'wizard/attendance_download_wizard_views.xml',
        'views/menu.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
    ],
    'license': 'LGPL-3',
    'external_dependencies': {
        'python': ['pyzk'],
    },
    'application': False,
}
