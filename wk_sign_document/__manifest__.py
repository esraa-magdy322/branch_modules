# -*- coding: utf-8 -*-
#################################################################################
#
#   Copyright (c) 2015-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
#   See LICENSE file for full copyright and licensing details.
#   If not, see <https://store.webkul.com/license.html/>
#
#################################################################################

{
    'name': 'Odoo Digital Sign Documents',
    'summary': 'This module allows to sign documents digitally.',
    'description': 'This module allows to sign documents digitally.',
    'category': 'Extra Tools',
    'version': '18.0.1.0',
    'author': 'Webkul Software Pvt. Ltd.',
    'license': 'Other proprietary',
    'website': 'https://store.webkul.com/',
    'depends': ['web', 'mail', 'sign'],
    'data': [
        'security/sign_security.xml',
        'security/ir.model.access.csv',
        # 'data/sign_sequence.xml',
        # 'data/sign_template.xml',
        'views/assets.xml',
        'views/sign_request_template_view.xml',
        'views/sign_request_view.xml',
        'views/sign_user_view.xml',
        'wizard/sign_request_view.xml',
        'views/menu_view.xml',
    ],
    'assets': {
        # 'web.assets_backend': [
        #     'wk_sign_document/static/src/js/systray.js',
        #     'wk_sign_document/static/src/js/sign_backend.js',
        #     'wk_sign_document/static/src/js/activity.js',
        # ],
        'web.assets_qweb': [
            'wk_sign_document/static/src/xml/systray.xml',
            'wk_sign_document/static/src/xml/sign_backend.xml',
            'wk_sign_document/static/src/xml/activity.xml',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'images': ['static/description/Banner.png'],
}