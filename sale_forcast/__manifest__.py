# -*- coding: utf-8 -*-
{
    'name': "sale_forcast",

    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",

    'description': """
        Long description of module's purpose
    """,

    'author': "My Company",
    'website': "http://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '18.0.0.1.0',

    # any module necessary for this one to work correctly
    'depends': ['base','sale', 'stock','product', 'barcodes', 'digest','stock_account','sale_stock'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/sale_order_views.xml',
        'report/report_stock_forecasted.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'sale_forcast/static/src/js/**/*',
            'sale_forcast/static/src/xml/**/*',
        ],
    },
    'license': 'LGPL-3',
}
