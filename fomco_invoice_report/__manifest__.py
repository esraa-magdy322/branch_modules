# -*- coding: utf-8 -*-

{
    'name': 'Custom Invoice Report',
    'version': '18.0.0.0',
    'license': 'LGPL-3',
    'category': 'Tools',
    'author': 'City Art',
    'depends': ['web', 'base', 'account'],
    'data': [
        "views/account_move.xml",
        "views/report_invoice.xml",
        # "reports/branch_invoice_reports.xml",
        # "reports/invoice_report_main.xml",
    ],

    'demo': [],
    'test': [],
}
