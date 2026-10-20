# -*- coding: utf-8 -*-
{

    'name': 'Tìm Kiếm Khách Hàng',
    'version': '16.0.20260922',
    'category': 'AUM Business System/ Reception',
    'summary': 'Tìm kiếm nhanh thông tin khách hàng, người tư vấn và trường học cho Lễ tân/HCNS qua SĐT',
    'description': """
        Module tra cứu khách hàng siêu tốc cho Lễ tân / HCNS.
        Khi nhập Số điện thoại khách hàng, hệ thống tự động tổng hợp dữ liệu từ 3 phân hệ:
        - CRM: Thông tin Cơ hội, Người tư vấn (TVTS), Đội tư vấn, Trường học đăng ký, Ngành học, Trạng thái.
        - APM: Thông tin Hồ sơ APM, Cán bộ APM phụ trách, Trường học đăng ký, Trạng thái.
        - SRM: Thông tin Sinh viên, Người chăm sóc SRM, Mã sinh viên, Trường học, Lớp học, Trạng thái học phí.
    """,
    'author': 'AUM Company',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'web',
        'crm',
        'th_crm',
        'th_apm',
        'th_srm'
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'wizard/th_customer_lookup_wizard_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'th_reception_lookup/static/src/js/reception_lookup.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
