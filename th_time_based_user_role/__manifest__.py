# -*- coding: utf-8 -*-
{
    'name': "Th Time-Based User Role",

    'summary': """
        Quản lý phân quyền người dùng theo thời gian trong Odoo""",

    'description': """
        Module này cho phép quản trị viên định nghĩa các vai trò (role) với các quyền cụ thể 
        và gán cho người dùng trong một khoảng thời gian xác định. Khi đến thời điểm đã cấu hình, 
        hệ thống sẽ tự động kích hoạt hoặc vô hiệu hóa các quyền tương ứng.
        
        Tính năng chính:
        - Quản lý vai trò theo thời gian
        - Lặp lại vai trò theo thời gian
        - Tự động kích hoạt/vô hiệu hóa quyền
        - Lịch sử thay đổi vai trò
    """,

    'author': "Dev 02",
    'website': 'https://aum.edu.vn/',
    'category': 'AUM Business System',
    'version': '16.0.1.0.0',
    'license': 'LGPL-3',

    'depends': [
        'base',
        'mail',
        'web',
        'base_automation',
    ],

    'data': [
        'security/ir.model.access.csv',
        'security/th_user_role_security.xml',
        'data/ir_cron_data.xml',
        'data/base_automation_data.xml',
        'views/th_user_role_views.xml',
        'views/th_user_role_line_views.xml',
        'views/th_role_category_views.xml',
        'views/th_role_history_views.xml',
        # 'views/res_users_views.xml',
        'views/menus.xml',
    ],

    'assets': {
        'web.assets_backend': [
        ],
    },

    'installable': True,
    'application': True,
    'auto_install': False,
}
