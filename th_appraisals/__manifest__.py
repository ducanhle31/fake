# -*- coding: utf-8 -*-
{
    'name': 'ABS Appraisals',
    'author': "TH Company",
    'summary': 'ABS Appraisals',
    'category': 'AUM Business System/ Appraisals',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'version': '16.0.28022025',
    'depends': ['hr_appraisal', 'form_readonly'],
    'data': [
        'security/ir.model.access.csv',
        'security/th_appraisal_security.xml',
        'views/res_config_settings.xml',
        'views/hr_appraisal_run.xml',
        'views/hr_appraisal_type.xml',
        'views/hr_appraisal.xml',
        'report/report.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
