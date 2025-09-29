{
    'name': "Sale & Manufacturing Specs",
    'author': "City Art",
    'category': 'Sale',
    'version': '18.0.0.1.0',
    'license': 'LGPL-3',
    'depends': ['base', 'sale', 'mrp', 'stock', 'stock_landed_costs', 'account','account_asset', 'material_purchase_requisitions',
                'product', 'purchase_stock','stock_account','contacts'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/manufacturing_inherit.xml',
        'views/sales_inherit.xml',
        'data/ir_cron_data.xml',
        'views/views.xml',
        'views/update_wizard.xml',
        'views/stock_inherit.xml',
        'views/partner_inherit.xml',
        'views/invoice_inherit.xml',
        'views/requisition_inherit.xml',
        'views/res_users_inherit.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            '/sales_manufacturing_specs/static/css/style.css',
        ],
    },
}