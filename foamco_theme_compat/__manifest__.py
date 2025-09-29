{
    'name': 'Foamco Theme Compatibility',
    'version': '18.0.1.0.0',
    'summary': 'Compatibility module for foamco_theme for Odoo 18',
    'description': """
        This module provides compatibility fixes for the foamco_theme module in Odoo 18.
        It replaces deprecated XPath expressions and ensures proper inheritance.
    """,
    'author': 'CityArt',
    'website': '',
    'category': 'Theme/Compatibility',
    'depends': [
        'base', 
        'web',
        'website',
        'website_sale',
    ],
    'data': [
        'views/footer_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': True,
}
