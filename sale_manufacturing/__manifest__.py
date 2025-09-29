# -*- coding: utf-8 -*-
{
    'name': "Sale Manufacturing Enhancement",
    'author': "Cityart",
    'category': 'sale',
    'version': '18.0.0.2.0',
    'license': 'AGPL-3',
    'depends': ['sales_manufacturing_specs'],
    'data': [
        'security/ir.model.access.csv',
        'wizards/mto_wizard.xml',
        'views/mrp.xml',
        'views/sale_order.xml',
        'views/stock_picking.xml',
    ],
}
