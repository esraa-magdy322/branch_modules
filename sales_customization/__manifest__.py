{
    'name': "Sales Customization",

    'description': """
        Long description of module's purpose
    """,
    'category': 'Sales',
    'version': '18.0.1.0',

    'depends': [
        'base',
        'sale_stock',
        'base_address_extended',
        'sales_manufacturing_specs',
    ],

    'data': [
        'security/security.xml',
        'views/warehouse_views.xml',
        'views/partner_views.xml',
        'views/sale_order_views.xml',
    ],
    'license': 'LGPL-3',
}
