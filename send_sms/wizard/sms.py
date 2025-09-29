
from odoo import fields, models, _


class ExtendSMSComposer(models.TransientModel):
    _inherit = 'sms.composer'

    def action_send_sms(self):
        gateway = self.env['gateway_setup'].search([],limit=1)
        number = self.recipient_single_number_itf
        active_id = self.env.context.get('active_id')
        
        my_model = self.env.context.get('active_model')
        message = self.env['send_sms'].render_template(self.body, 'res.partner', active_id)
        mobile_no = self.env['send_sms'].render_template(number, 'res.partner', active_id)
        self.env['send_sms'].send_sms_link(message, mobile_no,active_id,'res.partner',gateway)
        return True