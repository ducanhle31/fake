{
    'name': "th_message_queue",

    'summary': """
          THCompany""",

    'description': """
        THCompany
    """,

    'author': "AUM Việt Nam",
    'website': "http://www.aum.edu.vn",
    'version': '16.0.061225',

    'depends': ['th_base','th_setup_parameters', "th_srm"],

    'data': [
        "security/ir.model.access.csv",
        "views/th_queue_setting_view.xml",
        "views/setting_server.xml",
        "views/th_log_api_view.xml",
        "views/th_srm_tuition_view.xml"
    ],

    'application': True,
    'license': 'LGPL-3',

    # # ✅ Thêm dòng này để gọi hàm khởi động sau khi module load xong
    # 'post_init_hook': 'post_init_hook',
}
