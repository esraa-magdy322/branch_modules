from odoo import _, api, fields, models, tools
from odoo.exceptions import UserError, ValidationError
import requests
import urllib
import re
import logging

_logger = logging.getLogger(__name__)

class GateWaysetup(models.Model):
    _name = "gateway_setup"
    _description = "GateWay Setup"

    name = fields.Char(required=True, string='Name')
    gateway_url = fields.Char(required=True, string='GateWay Url')
    api_key = fields.Char(required=True,string='Api Key')
    sender_id = fields.Char(required=True, string='Sender ID')
    message = fields.Text('Message')
    mobile = fields.Char('Mobile')
    active = fields.Boolean(string='Active',default=False)

    def send_sms_link(self,sms_rendered_content,rendered_sms_to,record_id,model,gateway_url_id):
        # sms_rendered_content = sms_rendered_content.unicode('ascii', 'ignore')
        sms_rendered_content_msg = urllib.parse.quote_plus(sms_rendered_content)
        if rendered_sms_to:
            rendered_sms_to = re.sub(r' ', '', rendered_sms_to)
            if '+' in rendered_sms_to:
                rendered_sms_to = rendered_sms_to.replace('+', '')
            if '-' in rendered_sms_to:
                rendered_sms_to = rendered_sms_to.replace('-', '')

        send_url = gateway_url_id
        if rendered_sms_to:
            getway = gateway_url_id.gateway_url
            headers = {
                    "accept": "application/json",
                    "content-type": "application/json",
                    "Authorization": f"Bearer {gateway_url_id.api_key}"
                }

            payload = {
                "senderName": f"{gateway_url_id.sender_id}",
                "messageType": "text",
                "flashing": 0,
                "messageText": f"{sms_rendered_content_msg}",
                "recipients": f"{rendered_sms_to}"
            }
            
            try:
                response = requests.request("POST", url=getway, headers=headers, json=payload)
                return response
            except Exception as e:
                return e


    def sms_test_action(self):
        active_model = 'gateway_setup'
        message = self.env['send_sms'].render_template(self.message, active_model, self.id)
        mobile_no = self.env['send_sms'].render_template(self.mobile, active_model, self.id)
        response = self.send_sms_link(message, mobile_no,self.id,active_model,self)
        if response.status_code != 200:
            raise UserError(response.text)
