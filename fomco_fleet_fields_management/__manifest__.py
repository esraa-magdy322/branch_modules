# -*- coding: utf-8 -*-
# (C) Manara Mohamed manar.mohamed.abdelatif@gmail.com
{
    'name': "Fomco Fleet Fields Management",

    'summary': """
        Fomco Fleet Fields Management""",

    'description': """
        Fomco Fleet Fields Management
    """,

    'author': "Manara",
    'website': "manar.mohamed.abdelatif@gmail.com",

    'category': 'Services',
    'version': '18.0.0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'fleet'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        # 'security/fields_security.xml',
        'views/fleet_vehicle_view.xml',
    ]
}
