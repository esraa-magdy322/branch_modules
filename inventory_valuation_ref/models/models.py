# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class StockInventory(models.Model):
    _inherit = 'stock.valuation.layer'

    stock_ref = fields.Char(string="Stock Reference", related='stock_move_id.reference')
