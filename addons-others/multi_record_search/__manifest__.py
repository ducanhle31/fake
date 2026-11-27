{
    'name': 'Multi Record Search',
    'version': '16.1.06072026',
    'category': 'Tools',
    'summary': 'Multi Search Mixin for Odoo Models',
    'description': """
    This module provides a mixin that allows searching multiple records at once using special syntax:
    {term1 term2 term3}
    [term1, term2, term3]

    The mixin can be inherited by any model to enable multi-search functionality.
    """,
    'author': 'SeaTek',
    'license': 'LGPL-3',
    'depends': ['base','web'],
    'data': [],
    'installable': True,
    'auto_install': False,
    'application': False,
}