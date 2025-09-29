# -*- coding: utf-8 -*-
{
    'name': "Stop Negative Inventory Lines",
    'version': "18.0.0.1",
    "summary": "Control negative inventory valuation layers",
    "description": """This module allows you to control whether negative inventory valuation lines are created or not.""",
    "author": "https://cityart.my/",
    "license": "AGPL-3",
    "website": "https://cityart.my/",

    'category': 'Inventory/Inventory',

    # any module necessary for this one to work correctly
    'depends': ['base', 'stock_account'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/res_company_inherit.xml',
    ],

    'installable': True,
    'application': True,
    'auto_install': True,

}
