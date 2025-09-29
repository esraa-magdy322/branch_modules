# -*- coding: utf-8 -*-

from odoo import models, api, fields, _
from odoo.exceptions import ValidationError, UserError
import logging
import base64
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from datetime import datetime
import pytz

_logger = logging.getLogger(__name__)


class FomcoDeliverySlipStockPicking(models.Model):
    _inherit = 'stock.picking'

    def get_datenow_data(self):
        user_tz = self.env.user.tz or 'Asia/Riyadh'
        timezone = pytz.timezone(user_tz)
        utc_now = fields.Datetime.now()
        local_time = utc_now.astimezone(timezone)
        return local_time.strftime('%Y-%m-%d %H:%M:%S')


class FomcoDeliveryResUsers(models.Model):
    _inherit = 'res.users'

    def get_user_timezone(self):
        """Return pytz timezone object for the current user."""
        user_tz = self.env.user.tz or 'Asia/Riyadh'
        return pytz.timezone(user_tz)
