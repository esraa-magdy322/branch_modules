{
    'name': "Send SMS",
    'version': '18.0.0.2.0',
    'license': 'AGPL-3',
    'author': "Debasish Dash",
    'category': 'Tools',
    'summary':'You can use multiple gateway for multiple sms template to send SMS.',
    'description':'Allows you to send SMS to the mobile no.',
    'website': "http://www.debweb.com",
    'depends': ['base','web','sms'],
    'data': [
        'security/ir.model.access.csv',
        'view/send_sms_view.xml',
        # 'view/ir_actions_server_views.xml',
        'view/sms_track_view.xml',
        'view/gateway_setup_view.xml',
        # 'wizard/sms_compose_view.xml',
        'security/ir.model.access.csv',
    ],
    # 'images':['static/description/banner.png'],
    # 'license': 'LGPL-3',
    # 'assets': {
    #     'web.assets_backend': [
    #         'send_sms/static/src/js/sms.js',
    #     ],
    # },
    'installable':True,
    'auto_install':False,
}
