# -*- coding: utf-8 -*-
# (C) Manara Mohamed manar.mohamed.abdelatif@gmail.com
{
    'name': "Fomco Fields Management",

    'summary': """
        Fomco Fields Management""",

    'description': """
        Fomco Fields Management
    """,

    'author': "Manara",
    'website': "manar.mohamed.abdelatif@gmail.com",

    'category': 'Services',
    'version': '18.0.0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'stock', 'stock_account', 'sale_stock', 'fleet','hr'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'security/fields_security.xml',
        'views/stock_picking_view.xml',
    ]
}
