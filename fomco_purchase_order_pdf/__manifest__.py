# -*- coding: utf-8 -*-
# (C) Manara Mohamed manar.mohamed.abdelatif@gmail.com
{
    'name': "Fomco Purchase Order PDF",

    'summary': """
        Fomco Purchase Order PDF""",

    'description': """
        Fomco Purchase Order PDF
    """,

    'author': "Manara",
    'website': "manar.mohamed.abdelatif@gmail.com",

    'category': 'Purchase',
    'version': '18.0.0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'purchase', 'account'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'security/purchase_order_groups.xml',
        'report/fomco_footer_one_report.xml',
        'report/fomco_footer_two_report.xml',
        'report/fomco_header_report.xml',
        'report/fomco_layout_report.xml',
        'report/fomco_purchase_order_article_report.xml',
        'report/fomco_purchase_order_one_article_report.xml',
        'report/fomco_purchase_order_two_article_report.xml',
        'report/fomco_customer_invoice_article_report.xml',
        'report/fomco_customer_invoice_one_article_report.xml',
        'report/fomco_customer_invoice_two_article_report.xml',
    ]
}
