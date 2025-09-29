# -*- coding: utf-8 -*-
#################################################################################
# Author      : Webkul Software Pvt. Ltd. (<https://webkul.com/>)
# Copyright(c): 2015-Present Webkul Software Pvt. Ltd.
# License URL : https://store.webkul.com/license.html/
# All Rights Reserved.
#
#
#
# This program is copyright property of the author mentioned above.
# You can`t redistribute it and/or modify it.
#
#
# You should have received a copy of the License along with this program.
# If not, see <https://store.webkul.com/license.html/>
#################################################################################


from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)

class ManualMessageWizard(models.TransientModel):
    _name = "manual.message.wizard"
    _description = "Send manual message wizard"


    template_id = fields.Many2one('wk.sms.template', string='Template', required=True)
    
    def send_message(self):
        active_id = self.env[self._context.get('active_model')].browse(self._context.get('active_id'))
        if active_id:
            
            mobile = self.template_id._get_partner_mobile(active_id.partner_id)
            if mobile:
                self.template_id.send_sms_using_template(
                    mobile, self.template_id, obj=active_id)
                