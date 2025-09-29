# -*- coding: utf-8 -*-
{
    'name': "Transportation Requests",
    'author': "Cityart",
    'category': 'Payroll',
    'version': '18.0.0.1.0',
    'license': 'LGPL-3',
    'depends': ['base', 'hr', 'hr_payroll'],
    'data': [
        'security/ir.model.access.csv',
        'data/data.xml',
        'views/city_inherit.xml',
        'views/rule.xml',
        'views/transportation.xml',
    ],
}
