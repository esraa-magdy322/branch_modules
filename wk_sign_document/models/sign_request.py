# -*- coding: utf-8 -*-
#################################################################################
#
#   Copyright (c) 2015-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
#   See LICENSE file for full copyright and licensing details.
#   If not, see <https://store.webkul.com/license.html/>
#
#################################################################################

from odoo import models, _
from odoo.exceptions import UserError
import json
import logging
_logger = logging.getLogger(__name__)

# Global flag for TaqnyatSms availability
TAQNYAT_AVAILABLE = False

class SignRequestItem(models.Model):
    _inherit = "sign.request.item"

    def _send_sms(self):
        for rec in self:
            rec._reset_sms_token()
            is_taqnyt = self.env['ir.config_parameter'].sudo().get_param('wk_sign_document.is_taqnyt')
            token = self.env['ir.config_parameter'].sudo().get_param('wk_sign_document.taqnyt_token')
            sender = self.env['ir.config_parameter'].sudo().get_param('wk_sign_document.taqnyt_sender')
            if is_taqnyt and token and sender:
                rec.send_sms_taqnyt(token, sender)
            else:
                super(SignRequestItem, rec)._send_sms()


    def send_sms_taqnyt(self, token, sender):
        # Try to import the TaqnyatSms package at function call time
        try:
            from TaqnyatSms import client
            has_taqnyat = True
        except ImportError:
            _logger.warning("TaqnyatSms package not available. Falling back to default SMS method.")
            has_taqnyat = False
            
        if not has_taqnyat:
            return super(SignRequestItem, self)._send_sms()
            
        try:
            bearer = token
            body = _('Your confirmation code is %s', self.sms_token)
            recipients = [self.sms_number]
            sender = sender
            scheduled=''
            taqnyt = client(bearer)
            message = taqnyt.sendMsg(body, recipients, sender, scheduled)
            resp = json.loads(message)
            if resp.get('statusCode') not in [200,201]:
                e_class = UserError
                e = e_class(resp.get('message'))
                e.data = {'name': 'UserError', 'message': resp.get('message')}
                raise e
            return resp
        except Exception as e:
            _logger.error("Error sending SMS via Taqnyat: %s", str(e))
            return super(SignRequestItem, self)._send_sms()