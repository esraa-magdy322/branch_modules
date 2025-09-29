# -*- coding: utf-8 -*-

from odoo import models, fields, api


class FomcoFleetVehicleInherit(models.Model):
    _inherit = 'fleet.vehicle'

    operation_card_expiry_date = fields.Date(string='Operation Card Expiry Date', tracking=True)
    form_number = fields.Char(string='Form Number', tracking=True)
    form_expiry_date = fields.Date(string='Form Expiry Date', tracking=True)
    inspection_expiry_date = fields.Date(string='Inspection Expiry Date', tracking=True)
    model_category_id = fields.Many2one("fleet.vehicle.model.category", string='Model Category', tracking=True)

