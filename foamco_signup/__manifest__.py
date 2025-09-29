# -*- coding: utf-8 -*-
{
    'name': "Foamco SignUp",


    'description': 'SignUp form for Foamco website ',

    'author': "City Art",
    'website': "http://www.cityart.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/14.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'version': '18.0.1.0',

    # any module necessary for this one to work correctly
    'depends': ['auth_signup','send_sms'
    ],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/template.xml',
        # 'views/assets.xml',    
    ],

    'assets': {
        'web.assets_frontend': [
            '/foamco_signup/static/js/my_js.js',
        ],
    },
    'license': 'LGPL-3',


}
