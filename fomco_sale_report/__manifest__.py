# -*- coding: utf-8 -*-

{
    'name': "Fomco Sale Report",
    'summary': "Sale Reports",
    'description': """Sale Reports""",
    'author': "Neotechpvt Limited",
    'category': 'Sale',
    'version': '18.0.0.1',  # Updated version for Odoo 18
    'license': 'LGPL-3',
    'depends': [
        'base',
        'sale',
        'stock',
        'account',
    ],
    'data': [
        'data/decimal.xml',
        'views/account_move_line_inherit.xml',
        'views/report_sale.xml',
        'views/report_sale_with_header.xml',
        'views/report_sale_without_header.xml',
    ],
    'assets': {
        'web.report_assets': [
            '/fomco_sale_report/static/description/src/css/fomco_report_styles.css',
            '/fomco_sale_report/static/description/src/css/fomco_invoice_styles.css',
        ],
    },
    'demo': [
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
