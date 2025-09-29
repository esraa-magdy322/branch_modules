# -*- coding: utf-8 -*-
#################################################################################
#
#   Copyright (c) 2015-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
#   See LICENSE file for full copyright and licensing details.
#   If not, see <https://store.webkul.com/license.html/>
#
#################################################################################
from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    is_taqnyt = fields.Boolean(
        string="Want to send SMS using Taqnyt", 
        config_parameter='wk_sign_document.is_taqnyt')
    taqnyt_token = fields.Char(
        string='Token',
        config_parameter='wk_sign_document.taqnyt_token')
    taqnyt_sender = fields.Char(
        string='Sender',
        config_parameter='wk_sign_document.taqnyt_sender')
    

