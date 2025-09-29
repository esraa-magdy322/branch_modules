
{
    'name'          : 'Mottasl Whatsapp Messaging Gateway',
    "summary"       :  """Mottasl Whatsapp Messaging Gateway""",
    "version": "18.0.1.0",
    'description'   : """Mottasl Whatsapp Messaging Gateway""",
    'author'        : 'Webkul Software Pvt. Ltd.',
    'sequence'      : 1,
    'license'       : 'Other proprietary',
    'category'      : 'website',
    'depends'       : [
        'sms_notification',
    ],
    'data'          : [
                        'security/ir.model.access.csv',
                        'wizard/send_manual_message_wizard.xml',
                        'views/templates.xml',
                        'views/ir_cron.xml',
    ],
    'auto_install'  : False,
    'installable'   : True,
    'application'   : True,
    'pre_init_hook' : 'pre_init_check'
}
