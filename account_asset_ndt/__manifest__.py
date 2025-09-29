# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Assets Management with Non-Deductible Taxes (NDT)',
    'summary': 'Manage assets that are linked to items with non-deductible taxes',
    'description': '',
    'version': '18.0.1.0',
    'license': 'LGPL-3',
    'category': 'Accounting/Accounting',
    'depends': ['account_asset'],
    'data': [
        'views/account_asset_views.xml',
    ],
    'license': 'OEEL-1',
    'installable': True,
    'auto_install': True,
}
