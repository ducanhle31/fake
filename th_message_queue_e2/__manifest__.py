{
    'name': "th_message_queue_e2",

    'summary': """
          THCompany""",

    'description': """
        THCompany
    """,

    'author': "AUM Việt Nam",
    'website': "http://www.aum.edu.vn",
    'version': '20252711.00',

    'depends': ['th_message_queue'],

    'data': [
        "views/th_queue_setting_view.xml",
    ],

    'application': True,
    'license': 'LGPL-3',

    # # ✅ Thêm dòng này để gọi hàm khởi động sau khi module load xong
    # 'post_init_hook': 'post_init_hook',
}
