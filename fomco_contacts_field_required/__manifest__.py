# -*- coding: utf-8 -*-
{
    'name': "Company Type Field Required",

    'summary': """
        Company Type Field Required""",

    'description': """
        Company Type Field Required
    """,

    'author': "CityArt",
    'website': "",

    'category': 'Uncategorized',
    'version': '18.0.1.0',
    'license': 'LGPL-3',

    # any module necessary for this one to work correctly
    'depends': ['base', 'contacts', 'l10n_sa_edi'],

    # always loaded
    'data': [
        'views/res_partner_view.xml',
    ]
}
