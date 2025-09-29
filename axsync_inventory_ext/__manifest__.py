{
    'name': 'Draft Inventory Extension',
    'summary': 'All work about Inventory customization are done in this module specially in this module to Allow the draft transfer to list view',
    'category': 'Custom Tools',
    'version': '18.0.1.0',
    'license': 'LGPL-3',
    'author': 'Mohamed Gamal',
    'website': '',
    'depends': ['stock_enterprise', 'stock'],
    'data': [
        'views/stock_picking_type_views_ext.xml',
        'views/stock_picking_views_ext.xml',
    ],

    'installable': True,
    'auto_install': False,
}
