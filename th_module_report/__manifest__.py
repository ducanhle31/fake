# -*- coding: utf-8 -*-
{
    'name': "ABS Module Report",
    'summary': """Báo cáo các module""",
    'description': """Báo cáo các module""",
    'author': "AUM ITC",
    'version': '16.0.040425',
    'category': 'AUM Business System/ Report',
    'website': "https://aum.edu.vn/",
    'version': '1.0',
    'license': 'LGPL-3',
    'depends': [
        'th_apm', 'th_apm_b2b', 'th_apm_ome', 'th_apm_vstep', 'th_apm_ielts', 'th_apm_hsk', 'th_apm_jlpt'
    ],
    'data': [
        'security/ir.model.access.csv',
        'template/template_report_user.xml',
        'template/template_report_partner.xml',
        'wizard/th_report_apm_view.xml',
        'wizard/th_report_partner_apm_view.xml',
        'wizard/th_report_apm_ome_view.xml',
        'wizard/th_report_partner_apm_ome_view.xml',
        'wizard/th_report_partner_apm_vstep_view.xml',
        'wizard/th_report_apm_vstep_view.xml',
        'wizard/th_report_apm_ielts_view.xml',
        'wizard/th_report_partner_apm_ielts_view.xml',
        'wizard/th_report_apm_hsk_view.xml',
        'wizard/th_report_partner_apm_hsk_view.xml',
        'wizard/th_report_apm_jlpt_view.xml',
        'wizard/th_report_partner_apm_jlpt_view.xml',
        'views/menu.xml',
    ],
}
