# -*- coding: utf-8 -*-

{
    'name': 'Barcode Tax Price',
    'summary': 'Add Computed Field',
    'version': '18.0.0.0',
    'license': 'LGPL-3',
    'category': 'Stock',
    'author': 'Mohamed Gamal',
    'website': 'https://foamco.com.sa',
    'depends': ['web', 'base', 'stock', 'sale', 'website_sale'],
    'data': [
        "views/product_template_view.xml",
        "report/product_sml_barcode_reports_template.xml",
             ],
    'external_dependencies': {
        'python': ['asn1crypto'],
    },

    'demo': [],
    'application': True,

}
