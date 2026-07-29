# -*- coding: utf-8 -*-
{
    'name': "Data Masking",
    'summary': """
        Tạo bản sao lưu cơ sở dữ liệu và export được mask để bảo vệ dữ liệu nhạy cảm
        """,
        'description': """
            Mô-đun này cho phép tạo bản sao lưu cơ sở dữ liệu với chế độ mask dữ liệu được áp dụng.
            Ngoài ra, nó cũng cho phép mask dữ liệu khi export ra file (Excel, CSV, XML, JSON, v.v.)
            Thông tin nhạy cảm được mask trực tiếp ở cấp cơ sở dữ liệu để đạt hiệu quả.

            Tính năng:
            - Cấu hình các trường cần được mask
            - Xác định các kỹ thuật mask khác nhau (giá trị cố định, ngẫu nhiên, v.v.)
            - Tạo bản sao lưu cơ sở dữ liệu đầy đủ với dữ liệu được mask
            - Hỗ trợ cơ sở dữ liệu rất lớn
        """,
    'author': "AUM Company",
    'category': 'AUM Business System/ APM OME',
    'website': 'https://aum.edu.vn/',
    'version': '1.0',
    'depends': ['base', 'web'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_actions_server.xml',
        'views/th_data_masking_views.xml',
        'views/th_data_masking_export_history_views.xml',
        'views/th_database_backup_views.xml',
        'views/th_database_mask_manager_template.xml',
        'wizard/th_masked_backup_wizard.xml',
        'wizard/th_database_mask_confirm_wizard.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}