{
    'name': 'ABS FastAPI',
    'author': "TH Company",
    'summary': 'ABS widget',
    'category': 'AUM Business System/ Odoo FastAPI',
    "website": "https://github.com/OCA/rest-framework",
    "version": "16.0.0.1.240824.1",
    'description': "",
    'license': 'LGPL-3',
    'depends': [
        'fastapi',
        'th_srm',
        'th_apm',
        'crm',
        'queue_job',
    ],
    'data': [
        "data/queue_job_data.xml",
        "data/ir_cron_affiliate_sync.xml",
        "data/ir_cron_cleanup_log.xml",
        "data/ir_cron_b2b_sync.xml",
        "data/ir_cron_retry_sync.xml",
        "data/ir_cron_legacy_sync.xml",
        "security/ir.model.access.csv",
        "views/fastapi_endpoint_curd.xml",
        "views/th_log_api.xml",
        "views/th_access_auth.xml",
        "views/th_b2b_sync_outbox.xml",
        "views/fastapi_menu.xml",
        "views/th_b2b_res_config_settings.xml",
    ],

    'qweb': [],

    'installable': True,
    'application': True,
    'auto_install': False,
}
# -*- coding: utf-8 -*-
