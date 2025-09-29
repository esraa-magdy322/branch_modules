# -*- coding: utf-8 -*-
{
    'name': "allow partner tax duplication",
    "version": "18.0.1.0",

    "author": "https://cityart.my/",
    "license": "AGPL-3",
    "website": "https://cityart.my/",

    #'category': 'Accounting & Finance',

    # any module necessary for this one to work correctly
    'depends': ['base' ],

    # always loaded
    'data': [
        'views/res_partner_inherit.xml',
        # 'security/ir.model.access.csv',
    ],

    'installable': True,
    'application': True,
    'auto_install': False,

}
