# -*- coding: utf-8 -*-

{
    'name': "Fomco Delivery Slip Report PDF",

    'summary': """
        Fomco Delivery Slip Report PDF Management""",

    'description': """
        Fomco Delivery Slip Report PDF Management
    """,

    'author': "Manara",
    'website': "",

    # for the full list
    'category': 'Services',
    'version': '18.0.1.0',

    # any module necessary for this one to work correctly
    'depends': ['base', 'sale_management', 'stock', 'l10n_sa_edi', 'fomco_fields_management'],

    # always loaded
    'data': [
        'report/fomco_delivery_slip_footer_report.xml',
        'report/fomco_delivery_slip_new_report.xml',
        'report/fomco_delivery_slip_layout_report.xml',
    ]
}
