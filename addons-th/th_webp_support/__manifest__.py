# -*- coding: utf-8 -*-
{
    'name': 'TH WebP Image Support',
    'version': '16.0.25062026',
    'category': 'AUM Business System/ Base',
    'summary': 'Hỗ trợ hiển thị và upload ảnh định dạng WebP trên giao diện backend và chatter',
    'description': '''
        Module này cho phép:
        - Upload ảnh định dạng .webp lên các field image trên form view backend
        - Hiển thị đúng ảnh WebP trên giao diện (form view + chatter)
        - WebP attachment trong chatter được nhận dạng là ảnh (có thumbnail)
        - Patch backend Python: mimetype detection, PIL plugin, image processing
        - Patch frontend JS: ImageField magic word, mail Attachment.isImage
    ''',
    'author': 'TH Company',
    'website': 'https://aum.edu.vn/',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'web',
        'mail',
    ],
    'data': [],
    'assets': {
        'web.assets_backend': [
            'th_webp_support/static/src/js/webp_image_field_patch.js',
            'th_webp_support/static/src/js/webp_chatter_patch.js',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
}
