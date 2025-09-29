# -*- coding: utf-8 -*-
{
    'name': "auto_product_cost_update",
    "version": "18.0.1.0",

    "author": "https://cityart.my/",
    "license": "AGPL-3",
    "website": "https://cityart.my/",

    #'category': 'Accounting & Finance',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sales_manufacturing_specs', 'base_automation'],

    # always loaded
    'data': [
        'data/automated_actions.xml',
    ],

    'installable': True,
    'application': True,
}
