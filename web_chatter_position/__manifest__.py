# Copyright 2022 Hynsys Technologies
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

{
    "name": "Chatter Position",
    "summary": "Add an option to change the chatter position",
    "version": "16.2752024",
    'author': 'AUM Company',
    'website': 'https://aum.edu.vn/chatter_position',
    "license": "LGPL-3",
    'category': 'AUM Business System/',
    "depends": ["web", "mail"],
    "data": ["views/res_users.xml", "views/web.xml"],
    "assets": {
        "web.assets_backend": [
            "/web_chatter_position/static/src/**/*.js",
        ],
    },
}
